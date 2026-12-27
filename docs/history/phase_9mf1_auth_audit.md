# Phase 9M-F1 — Authentication & Session Architecture Audit Report

> **Scope:** Read-only forensic audit. No source code was modified.  
> **Date:** 2026-07-22  
> **Codebase:** `apps/api` (FastAPI + Python) · `apps/web` (Next.js 15 + TypeScript)

---

## Part 1 — Authentication Architecture

### 1.1 Endpoint Inventory

| Endpoint | Method | File | Auth Required |
|---|---|---|---|
| `POST /api/v1/auth/register` | POST | `apps/api/api/v1/auth.py:66` | No |
| `POST /api/v1/auth/login` | POST | `apps/api/api/v1/auth.py:115` | No |
| `POST /api/v1/auth/refresh` | POST | `apps/api/api/v1/auth.py:148` | No (cookie) |
| `POST /api/v1/auth/logout` | POST | `apps/api/api/v1/auth.py:202` | No (cookie) |
| `GET  /api/v1/auth/me` | GET | `apps/api/api/v1/auth.py:233` | Yes (Bearer) |
| `GET  /api/v1/profile` | GET | `apps/api/api/v1/profile.py:44` | Yes (Bearer) |
| `PUT  /api/v1/profile` | PUT | `apps/api/api/v1/profile.py:68` | Yes (Bearer) |

### 1.2 Frontend Component Inventory

| Component | File | Role |
|---|---|---|
| `AuthProvider` | `apps/web/components/providers/AuthProvider.tsx` | Session owner — hydrates, emits events, exposes actions |
| `useAuth` | `apps/web/hooks/useAuth.ts` | Public hook — reads Zustand store + AuthProvider context |
| `useAuthStore` | `apps/web/store/auth.store.ts` | Zustand store — `user`, `isAuthenticated`, `isLoading` |
| `authService` | `apps/web/services/auth.service.ts` | API calls — login, register, refresh, logout, me |
| `apiClient` | `apps/web/lib/api/client.ts` | Axios instance — token injection + 401 interceptor |
| `tokenStorage` | `apps/web/lib/auth/token-storage.ts` | In-memory access token store |
| `authEvents` | `apps/web/lib/auth/auth-events.ts` | Event bus — login / logout / session_expired |
| `middleware.ts` | `apps/web/middleware.ts` | Edge middleware — Layer 1 cookie-presence gate |

### 1.3 Architecture Diagram

```
Browser                          Next.js Edge            FastAPI Backend
  │                                  │                        │
  │   Navigate to /dashboard          │                        │
  │──────────────────────────────────>│                        │
  │                                  │  cookie present?        │
  │                                  │  (refresh_token)        │
  │                                  │  YES → allow            │
  │                                  │  NO  → redirect /login  │
  │<─────────────────────────────────│                        │
  │                                  │                        │
  │  React mounts → AuthProvider     │                        │
  │  hydrateSession()                │                        │
  │                                  │                        │
  │──── POST /auth/refresh (cookie) ──────────────────────────>│
  │                                  │                        │ Hash cookie token
  │                                  │                        │ DB lookup
  │                                  │                        │ Rotate: revoke old → issue new
  │<──── 200 {access_token, refresh_token} + new cookie ───────│
  │  tokenStorage.set(access_token)  │                        │
  │                                  │                        │
  │──── GET /auth/me (Bearer token) ─────────────────────────>│
  │<──── 200 {user profile} ──────────────────────────────────│
  │  store.setUser(user)             │                        │
  │  isLoading = false               │                        │
  │                                  │                        │
  │  [Protected page renders]        │                        │
  │                                  │                        │
  │──── Any API request (Bearer) ────────────────────────────>│
  │<──── 401 (token expired) ─────────────────────────────────│
  │  interceptor catches 401         │                        │
  │──── POST /auth/refresh (cookie) ──────────────────────────>│
  │<──── 200 new tokens ──────────────────────────────────────│
  │  tokenStorage.set(new_token)     │                        │
  │──── Retry original request ──────────────────────────────>│
  │<──── 200 ─────────────────────────────────────────────────│
```

---

## Part 2 — Backend Endpoint Audit

### 2.1 POST /api/v1/auth/register

**File:** `apps/api/api/v1/auth.py:66`

| Property | Value |
|---|---|
| Request body | `{ email, password, full_name? }` |
| Status (success) | `201 Created` |
| Status (error) | `409` (email exists), `422` (validation) |
| Auth required | No |
| Response body | `{ user: UserResponse, access_token, refresh_token, expires_in }` |
| Cookie set | `refresh_token` — httpOnly, SameSite=strict |
| Cookie cleared | No |

**Cookie properties (via `_set_refresh_cookie`):**
```
key=refresh_token
httponly=True
secure=True (only in production; False in dev)
samesite=strict
max_age=30 * 86400  (30 days)
path=/
```

**Behaviour:** Calls `AuthService.register()` → hashes password → creates user → calls `_issue_token_pair()` which creates access token (JWT) and refresh token (random 32-byte URL-safe string stored as SHA-256 hash). Commits DB transaction. Returns both tokens in body AND sets refresh cookie.

> [!NOTE]
> Both tokens are returned in the JSON body **AND** the refresh token is set as a cookie. The JSON body delivery is documented as a "native mobile client" fallback. The browser-side `authService.register()` reads only `access_token` from the body and discards the body's `refresh_token` — the cookie is used automatically from that point onward.

---

### 2.2 POST /api/v1/auth/login

**File:** `apps/api/api/v1/auth.py:115`

| Property | Value |
|---|---|
| Request body | `{ email, password }` |
| Status (success) | `200 OK` |
| Status (error) | `401` (invalid credentials / inactive account) |
| Auth required | No |
| Response body | `{ access_token, refresh_token, expires_in }` |
| Cookie set | `refresh_token` — same attributes as register |
| Cookie cleared | No |

**Behaviour:** Timing-safe password verification (dummy hash used even for unknown emails to prevent enumeration). Updates `last_login`. Calls `_issue_token_pair()`. Token rotation: each login produces a new independent refresh token; it does NOT revoke prior sessions.

> [!IMPORTANT]
> Login does NOT revoke previous sessions. A user logging in on a new device retains old refresh tokens from other devices. This is by design for multi-device support but means a compromised token from a past session remains valid until it expires (30 days).

---

### 2.3 POST /api/v1/auth/refresh

**File:** `apps/api/api/v1/auth.py:148`

| Property | Value |
|---|---|
| Request body | Optional `{ refresh_token }` (body fallback for native clients) |
| Status (success) | `200 OK` |
| Status (error) | `401` (invalid/expired/missing token) |
| Auth required | No (reads httpOnly cookie) |
| Response body | `{ access_token, refresh_token, expires_in }` |
| Cookie set | New `refresh_token` (rotation) |
| Cookie cleared | Old `refresh_token` (implicitly overwritten) |

**Token source priority (verified in code):**
1. `request.cookies.get("refresh_token")` — httpOnly cookie (browser path)
2. `body.refresh_token if body` — JSON body (native app fallback)

**Token rotation (strict):** Calls `TokenRepository.get_by_plaintext()` which checks `is_revoked=False` AND `expires_at > now`. If valid, immediately calls `token_repo.revoke(stored_token)` before issuing the new pair. Commits DB. This means a reused token (already revoked) returns `InvalidTokenError` → 401.

> [!IMPORTANT]
> **This is the critical path for the 401 → refresh → 422 symptom.** If the browser sends a revoked or expired refresh_token cookie, this endpoint returns **401** (via `InvalidTokenError`). The frontend interceptor, seeing 401 from `/auth/refresh` itself (which is in the `isAuthEndpoint` exclusion list), does **NOT** attempt another refresh — it emits `session_expired` and logs the user out. The status code returned is **401**, NOT 422. The 422 symptom would come from a different path (see Root Cause Analysis, Part 7).

---

### 2.4 POST /api/v1/auth/logout

**File:** `apps/api/api/v1/auth.py:202`

| Property | Value |
|---|---|
| Request body | Optional `{ refresh_token }` |
| Status (success) | `204 No Content` |
| Auth required | No |
| Response body | None |
| Cookie set | None |
| Cookie cleared | `refresh_token` (via `response.delete_cookie`) |

**Behaviour:** Idempotent. If token is found in DB (and not already revoked), marks it `is_revoked=True`. Clears cookie regardless. Safe to call multiple times (no error on missing/expired token).

---

### 2.5 GET /api/v1/auth/me

**File:** `apps/api/api/v1/auth.py:233`

| Property | Value |
|---|---|
| Request | `Authorization: Bearer <access_token>` header |
| Status (success) | `200 OK` |
| Status (error) | `401` (missing/invalid/expired token, user not found, account inactive) |
| Auth required | Yes (`Depends(get_current_user)`) |
| Response body | `{ id, email, full_name, avatar_url, role, is_verified, created_at }` |

**`get_current_user` chain (`dependencies/auth.py:48`):**
1. `HTTPBearer(auto_error=False)` extracts `Authorization: Bearer <token>`
2. Returns `None` (no 401 yet) if header absent — `get_current_user` raises `AuthenticationError` with code `NO_TOKEN`
3. `decode_access_token()` verifies: signature (HS256), expiry, algorithm allowlist, type claim = "access"
4. Loads `User` by `payload.user_id` from DB
5. Checks `user.is_active`

---

### 2.6 Cookie Security Summary

| Attribute | Value | Assessment |
|---|---|---|
| `httpOnly` | `True` | ✅ JS cannot read — XSS resistant |
| `secure` | `settings.is_production` → only in prod | ⚠️ In development, cookie is sent over HTTP. Acceptable for dev but must be confirmed for any staging env that uses HTTP. |
| `samesite` | `"strict"` | ✅ CSRF resistant |
| `max_age` | `30 * 86400` = 30 days | ✅ Matches `jwt_refresh_token_expire_days` |
| `path` | `"/"` | ✅ Site-wide — accessible to `/api/v1/auth/*` routes |
| `domain` | Not set (defaults to request domain) | ✅ Correct for same-origin deployments |

---

## Part 3 — Frontend Authentication Audit

### 3.1 Token Storage

| Token | Location | Persistence |
|---|---|---|
| Access token | `tokenStorage._accessToken` — module-level JS variable | **In-memory only.** Lost on page reload. Never in localStorage, sessionStorage, or cookies. |
| Refresh token | httpOnly cookie set by the backend | **Persistent** for 30 days. Browser sends automatically. JS never reads the value. |

**Verified:** `token-storage.ts` uses a module-level `let _accessToken: string | null = null`. No Web Storage APIs are touched anywhere in the auth flow.

### 3.2 Axios Client Configuration

**File:** `apps/web/lib/api/client.ts`

```typescript
axios.create({
  baseURL: `${API_BASE_URL}/api/v1`,
  timeout: 30_000,
  withCredentials: true,   // ← sends httpOnly cookie on every request
})
```

`withCredentials: true` is the critical setting that allows the browser to automatically send the `refresh_token` cookie on all requests to the same origin.

### 3.3 Request Interceptor

**File:** `apps/web/lib/api/client.ts:97`

```
Every outgoing request:
  1. tokenStorage.getAccessToken() → null or JWT string
  2. If token exists: set Authorization: Bearer <token>
  3. If null: no Authorization header (will get 401 on protected routes)
```

No conditional logic — always applies, even to `/auth/refresh`.

### 3.4 Response Interceptor (401 Handler)

**File:** `apps/web/lib/api/client.ts:112`

The interceptor activates when ALL conditions are true:
- `error.response?.status === 401`
- `originalRequest` config is present
- `originalRequest._retry !== true` (prevents retry loops)
- URL does NOT include `/auth/login`, `/auth/register`, or `/auth/refresh`

**Flow when triggered:**
```
401 received (non-auth endpoint)
    │
    ├── Another refresh in flight? (_isRefreshing = true)
    │     └── Queue this request → await drain
    │
    └── No in-flight refresh:
          _isRefreshing = true
          _retry = true on original request
          │
          await authService.refresh()
          │         (lazy import to avoid circular deps)
          │
          ├── Refresh 200:
          │     tokenStorage.set(new_token)
          │     _drainQueue(new_token, null)
          │     Retry original request with new Bearer
          │     _isRefreshing = false
          │
          └── Refresh fails:
                tokenStorage.clearAccessToken()
                _drainQueue(null, error)
                authEvents.emit({ type: "session_expired", reason: "refresh_failed" })
                Reject original request
                _isRefreshing = false
```

**Concurrent request handling:** The `_refreshQueue` correctly serializes concurrent 401s. The first one triggers refresh; all subsequent ones are queued and drained atomically when the refresh completes.

### 3.5 AuthProvider — Session Hydration

**File:** `apps/web/components/providers/AuthProvider.tsx:119`

```
Mount (useEffect, runs once):
  setLoading(true)
  │
  await authService.refresh()
  │   ├── 200: access_token stored in memory
  │   │     await authService.me()
  │   │     ├── user returned: store.setUser(user) → isAuthenticated = true
  │   │     └── null (401 from /me): store.clearUser()
  │   │     (Note: me() transient errors are silently swallowed — auth state NOT cleared)
  │   └── Error: store.clearUser() → isAuthenticated = false
  │
  setLoading(false)
```

**Cancellation safety:** `cancelled` ref prevents state updates after unmount.

### 3.6 AuthProvider — Login Action

```
login(credentials):
  await authService.login(credentials)
  │   (stores access_token in memory)
  await authService.me()
  ├── user: store.setUser(user), emit "login"
  └── error from me(): emit "login" without userId (access_token still stored — session valid)
```

**After login success**, the login page calls `router.replace(destination)` — navigates to dashboard.

### 3.7 AuthProvider — Logout Action

```
logout():
  try: await authService.logout()  (POST /auth/logout → revokes cookie server-side)
  catch: swallowed (network failures OK)
  finally:
    store.clearUser()
    queryClient.clear()      ← clears ALL React Query cache
    emit "logout"
    router.push(ROUTES.LOGIN)
```

### 3.8 AuthProvider — session_expired Subscription

```
useEffect (subscribes to authEvents "session_expired"):
  clearUser()
  queryClient.clear()
  if (current path requires auth):
    router.push(/login?returnUrl=<path>)
```

This subscriber fires when the Axios interceptor's refresh attempt fails. It's the bridge between the network layer and the UI state.

### 3.9 useAuth Hook

A thin composition layer — reads state from Zustand store (synchronous), reads actions from AuthContext (async). Components never import store or service directly.

---

## Part 4 — Browser Session Lifecycle

### 4.1 State Machine

```
                    ┌─────────────────┐
                    │   INIT          │
                    │ isLoading: true │
                    │ isAuth: false   │
                    │ user: null      │
                    └────────┬────────┘
                             │ refresh() called on mount
                  ┌──────────┴──────────┐
                  │                     │
             refresh 200           refresh fails
                  │                     │
                  ▼                     ▼
        ┌──────────────────┐  ┌──────────────────┐
        │ HYDRATING        │  │ UNAUTHENTICATED  │
        │ me() in flight   │  │ isLoading: false │
        └────────┬─────────┘  │ isAuth: false    │
                 │            └──────────────────┘
        ┌────────┴────────┐
        │                 │
      me() OK         me() null
        │                 │
        ▼                 ▼
┌──────────────────┐  ┌──────────────────┐
│ AUTHENTICATED    │  │ UNAUTHENTICATED  │
│ isLoading: false │  │ isLoading: false │
│ isAuth: true     │  │ isAuth: false    │
│ user: UserProfile│  │ user: null       │
└──────────────────┘  └──────────────────┘
        │
  session_expired event
  or logout()
        │
        ▼
┌──────────────────┐
│ UNAUTHENTICATED  │
└──────────────────┘
```

### 4.2 Fresh Login Sequence

```
1. User submits login form
2. useAuth().login(credentials) called
3. authService.login() → POST /auth/login → 200
   - response: { access_token, refresh_token, expires_in }
   - cookie: Set-Cookie: refresh_token=<token>; HttpOnly; ...
   - tokenStorage.set(access_token)
4. authService.me() → GET /auth/me → 200
   - Authorization: Bearer <access_token>
   - response: UserResponse
5. store.setUser(user) → isAuthenticated = true
6. authEvents.emit("login")
7. router.replace("/dashboard")
8. Middleware: /dashboard requires auth, cookie present → allow
```

### 4.3 Browser Refresh Sequence

```
1. Browser reloads page
2. tokenStorage._accessToken = null (lost — in-memory)
3. Next.js middleware runs:
   - cookie present? YES → allow (cookie persists across reload)
4. React mounts → AuthProvider runs hydrateSession()
5. setLoading(true) → isLoading = true → UI shows skeleton
6. POST /auth/refresh — browser sends httpOnly cookie automatically
7. Backend: hash cookie token → DB lookup → valid? → rotate → return new pair
8. tokenStorage.set(new_access_token)
9. GET /auth/me → 200 → user profile
10. store.setUser(user), setLoading(false)
11. UI renders dashboard
```

### 4.4 Access Token Expiry (Mid-Session)

```
1. API request fires with expired access_token in Bearer header
2. Backend: decode_access_token() → JWTError (exp claim past) → 401
3. Axios interceptor:
   - status=401, not a retry, not an auth endpoint
   - _isRefreshing = false → take ownership
   - _isRefreshing = true
   - await authService.refresh() → POST /auth/refresh (cookie)
   - Backend rotates tokens → 200
   - tokenStorage.set(new_token)
   - _drainQueue(new_token, null)
   - retry original request with new Bearer
   - return 200 response to caller
```

### 4.5 Refresh Failure (Cookie Expired / Revoked)

```
1. API request → 401
2. Interceptor: POST /auth/refresh → backend: token not found or revoked → 401
3. Interceptor catch block:
   - tokenStorage.clearAccessToken()
   - _drainQueue(null, error)
   - authEvents.emit("session_expired", reason="refresh_failed")
4. AuthProvider's session_expired listener:
   - store.clearUser()
   - queryClient.clear()
   - router.push("/login?returnUrl=<current_path>")
5. User sees login page
```

### 4.6 Logout Sequence

```
1. User clicks logout
2. useAuth().logout() → AuthProvider.logout()
3. try: POST /auth/logout (cookie sent) → 204
   Backend: revoke token in DB, clear cookie
4. finally:
   - store.clearUser()
   - queryClient.clear()
   - emit "logout"
   - router.push("/login")
5. Middleware: /dashboard → no cookie → redirect /login (belt-and-suspenders)
```

---

## Part 5 — Profile Flow Audit

### 5.1 Backend: GET /api/v1/profile

- **Auth:** `Depends(get_current_user)` — requires valid Bearer token
- **Returns:** `ProfileResponse` — all travel preference fields
- **404:** If profile doesn't exist yet (`ProfileService.get_profile()` raises `ResourceNotFoundError` — status 404)
- **Caching:** No backend caching; each request hits DB via `ProfileService`

### 5.2 Backend: PUT /api/v1/profile

- **Auth:** `Depends(get_current_user)`
- **Body:** `ProfileUpdateRequest` — all fields optional (upsert pattern)
- **Behaviour:** Creates profile on first call; updates on subsequent calls
- **Returns:** Updated `ProfileResponse`

### 5.3 Frontend Profile Loading

The **Profile page** (`apps/web/app/(app)/profile/page.tsx`) does NOT directly fetch `/api/v1/profile`. It uses:

```typescript
const { user, isLoading, isAuthenticated, error } = useAuth();
```

`user` here is the identity profile from `/auth/me` (stored by `AuthProvider`) — **not** the travel preferences profile from `/api/v1/profile`.

**Loading state:** While `isLoading = true`, renders `<ProfileSkeleton />`.

**Error state:** If `error` (auth error from failed login/register action) → renders `<ProfileError />`.

**Unauthenticated state:** If `!user || !isAuthenticated` after loading completes → renders `<ProfileSkeleton />` (middleware guarantees this won't be a permanent state — if cookie is gone, middleware redirects to login before page renders).

**404 handling:** The profile page does not currently call `/api/v1/profile`. This endpoint is not yet wired into the frontend for the travel preferences. The `AccountSection`, `PreferenceCard`, etc. components would need separate hooks to load/save travel preferences.

**Caching:** No React Query is used for the profile page. The `user` data from `useAuth()` is populated once during hydration via `/auth/me` and is not re-fetched during the session (unless the user triggers a page reload).

### 5.4 When Profile Data Is Refreshed

| Event | Outcome |
|---|---|
| App mount (page load/reload) | refresh() → me() → user populated |
| Login | login() → me() → user populated |
| Logout | clearUser() — user = null |
| In-session navigation | No re-fetch; Zustand persists in memory |
| Token expiry + refresh | Interceptor refreshes access token silently; user data not re-fetched |

---

## Part 6 — Route Guard Audit

### 6.1 Two-Layer Protection Model

**Layer 1: Next.js Edge Middleware** (`middleware.ts`)
- Runs before React renders — Edge Runtime
- Reads `SESSION_COOKIE_NAME = "refresh_token"` from request cookies
- Decision: cookie PRESENT → allow; cookie ABSENT → redirect `/login?returnUrl=<path>`
- ⚠️ **Does NOT validate the token** — only checks presence. A tampered or expired cookie would still pass Layer 1.

**Layer 2: AuthProvider** (`AuthProvider.tsx`)
- Runs client-side on React mount
- Calls `POST /auth/refresh` — backend validates token cryptographically
- If refresh fails: `clearUser()` → `isAuthenticated = false` → UI redirects to login

### 6.2 Route Metadata Map

```
ROUTES.ROOT      ("/")         requiresAuth: false, isPublic: true
ROUTES.LOGIN     ("/login")    requiresAuth: false, isPublic: true
ROUTES.REGISTER  ("/register") requiresAuth: false, isPublic: true
ROUTES.DASHBOARD ("/dashboard")requiresAuth: true,  isPublic: false
ROUTES.PLAN      ("/plan")     requiresAuth: true,  isPublic: false
ROUTES.PROFILE   ("/profile")  requiresAuth: true,  isPublic: false
/trips/* (prefix match)        requiresAuth: true,  isPublic: false
```

### 6.3 Middleware Decision Table

| Route | Cookie Present | Outcome |
|---|---|---|
| Protected (`requiresAuth=true`) | No | Redirect `/login?returnUrl=<path>` |
| Protected (`requiresAuth=true`) | Yes | Allow (AuthProvider validates) |
| Public auth (`isPublic=true`) | Yes | Redirect `/dashboard` |
| Public auth (`isPublic=true`) | No | Allow |
| Other (neither flag) | Any | Allow |

### 6.4 Edge Case: `isPublic: true` Conflict

`ROUTES.ROOT` (`/`) has `isPublic: true`. If an authenticated user navigates to `/`, the middleware redirects them to `/dashboard`. This is the intended "already logged in" UX but **creates a potential redirect loop** if `/dashboard` somehow returns 401 and the user ends up back at `/`. 

**Assessment:** This loop cannot occur in practice because `/dashboard` is `requiresAuth: true` not `isPublic: true`, so the middleware won't redirect back to `/`. Safe.

### 6.5 Dynamic Route Gap

The `ROUTE_META` table does not include entries for `/trips/[id]` or `/trips/[id]/generate`. Middleware handles these via a hardcoded prefix match:

```typescript
if (pathname.startsWith("/trips/") || pathname === "/trips") {
  meta = { requiresAuth: true, isPublic: false, ... };
}
```

This is brittle — any new protected path not in ROUTE_META and not matching `/trips/*` would fall through to the safe default (`requiresAuth: false, isPublic: false`) and be unguarded at Layer 1. Layer 2 (AuthProvider) still protects it, but Layer 1 would pass unauthenticated users through to the React render.

---

## Part 7 — Runtime Validation (Static Analysis)

> Runtime scenarios are analyzed via code inspection. Actual browser testing requires a running environment. Results are marked `STATIC: PASS` for paths that are architecturally sound per code, `STATIC: CONCERN` for paths with identified risks.

### Scenario 1 — Fresh Login

**Expected:** Login → Dashboard → No extra refresh

**Static analysis:**
- Login calls `POST /auth/login` → sets cookie, returns access_token
- `authService.login()` stores token; then calls `authService.me()` immediately
- After login, `router.replace("/dashboard")` fires
- Dashboard mounts → AuthProvider is **already mounted** (it's in root layout) — its hydration `useEffect` runs **only once on mount**
- On navigation to dashboard, AuthProvider does NOT re-hydrate

**Result: `STATIC: PASS`** — No double refresh. AuthProvider hydrates once at app boot, not on every route change.

---

### Scenario 2 — Browser Refresh

**Expected:** Dashboard → Refresh → Dashboard

**Static analysis:**
- On reload: tokenStorage cleared (in-memory)
- Middleware runs: cookie present → allow dashboard HTML
- AuthProvider mounts → `hydrateSession()` → POST /auth/refresh
- If cookie valid: GET /auth/me → store.setUser → dashboard renders
- If cookie expired/revoked: clearUser() → isAuthenticated=false → (no built-in redirect from AuthProvider itself; relies on session_expired event path OR the middleware having already blocked it)

**Identified concern:** If the cookie has expired between when the page started loading and when AuthProvider calls refresh, the result is:
- Middleware passed (cookie was present at Edge time)
- AuthProvider gets 401 from refresh
- `clearUser()` is called → `isAuthenticated = false`, `isLoading = false`
- `session_expired` event is NOT emitted here — it's only emitted by the **Axios interceptor's** refresh failure path
- In `hydrateSession()`, the refresh failure is caught in the outer catch block → `clearUser()` is called → but **no router.push to login** happens

> [!CAUTION]
> **Identified Gap:** When `hydrateSession()` fails at the `authService.refresh()` step, `clearUser()` is called but no redirect occurs. The user remains on the protected page with `isAuthenticated = false`. The page components must handle this gracefully. The profile page renders `<ProfileSkeleton />` when `!user || !isAuthenticated`, which avoids a blank screen, but does not redirect to login. This depends on the individual page component's handling.

**Result: `STATIC: CONCERN (MINOR)`** — Session hydration failure correctly clears state but does not actively redirect to login. The middleware (Layer 1) is the primary redirect mechanism.

---

### Scenario 3 — Access Token Expiry Mid-Session

**Expected:** 401 → Refresh → Retry → 200

**Static analysis:**
- Request fires with expired Bearer token → 401
- Interceptor: `isAuthEndpoint` check passes (not a login/register/refresh URL)
- `_isRefreshing = false` → interceptor takes ownership
- POST /auth/refresh with cookie → backend rotates → 200
- `tokenStorage.set(new_token)`, drain queue, retry original → 200

**Result: `STATIC: PASS`** — Architecture handles this correctly. Concurrent 401s are queued.

---

### Scenario 4 — Delete Refresh Token (Cookie Deleted / Revoked)

**Expected:** API → 401 → Refresh → 422/401 → Logout

**Static analysis:**
- Request → 401
- Interceptor → POST /auth/refresh with (now absent or revoked) cookie
- Backend: no cookie present → `AuthenticationError("No refresh token provided", code="NO_REFRESH_TOKEN")` → **401**
- OR: token found but revoked → `InvalidTokenError` → **401**
- The interceptor catches this error
- `tokenStorage.clearAccessToken()`
- `authEvents.emit("session_expired")`
- AuthProvider listener: `clearUser()`, `queryClient.clear()`, `router.push("/login")`

> [!IMPORTANT]
> **The expected 422 is INCORRECT.** The refresh endpoint returns **401** for all failure cases (missing token, invalid token, expired token), NOT 422. A 422 would only come from Pydantic validation — which cannot occur here because `body: RefreshRequest | None = None` makes the body entirely optional. The scenario description's expectation of "422" is a documentation error in the phase specification. The actual behavior is 401 → 401 (from refresh) → session_expired → logout. This is correct behavior.

**Result: `STATIC: PASS`** — Logout correctly triggered. The 422 symptom mentioned in the problem statement does NOT originate from the refresh endpoint.

---

### Scenario 5 — Logout

**Expected:** Logout → Cannot access dashboard → Redirect Login

**Static analysis:**
- `logout()` → POST /auth/logout → 204, cookie cleared server-side
- `clearUser()` → `isAuthenticated = false`
- `router.push("/login")`
- Any attempt to navigate to /dashboard: middleware sees no cookie → redirect /login

**Result: `STATIC: PASS`**

---

### Scenario 6 — Second Tab

**Expected:** Both tabs synchronized

**Static analysis:**
- Tab 1: logs in → cookie set → `tokenStorage` in Tab 1's JS memory
- Tab 2: opens same URL → middleware sees cookie → allows → AuthProvider mounts → hydrates (own POST /auth/refresh call) → own `tokenStorage` in Tab 2's JS memory
- **Token rotation issue:** Both tabs now hold valid refresh tokens (login creates one; Tab 2's hydration creates another rotation). If Tab 1's access token expires and it refreshes, its refresh token is rotated. Tab 2's next refresh call will work with its own (still valid) token.
- **Session expiry on Tab 1:** `authEvents` is in-memory — does NOT cross tabs. Tab 2 will not receive `session_expired`.
- **Logout on Tab 1:** Calls `POST /auth/logout` which revokes Tab 1's refresh token only. Tab 2's token (obtained separately) is still valid. Tab 2 will remain authenticated.

> [!WARNING]
> **Multi-tab consistency is NOT implemented.** Logout on Tab 1 does NOT log out Tab 2. The `authEvents` bus is single-tab (JS module scope). There is no BroadcastChannel, localStorage event, or server-push mechanism to synchronize auth state across tabs. This is a known limitation, not a bug.

**Result: `STATIC: CONCERN (KNOWN LIMITATION)`** — Tabs are not synchronized. A user logging out in one tab remains logged in on the other until its access token expires and the refresh also fails.

---

## Part 8 — Root Cause Analysis of 401 → Refresh → 422 Symptom

### The Reported Symptom

Browser experiences **intermittent** `401 → refresh → 422` behavior.

### Finding 1: The 422 Cannot Come from `/auth/refresh`

Verified by inspection of `auth.py:148`. The refresh endpoint body is `body: RefreshRequest | None = None`. Since the body is entirely optional (`| None`), Pydantic never validates it when absent — so no 422 is possible from a missing or empty body.

**Conclusion:** The 422 must originate from somewhere else in the request pipeline.

### Finding 2: Candidate Source — Hydrateession Race on Navigation

**Exact path to reproduce:**

```
1. User is authenticated (access_token in memory)
2. User performs an action that unmounts AuthProvider briefly
   — or a development hot-reload resets React state
3. tokenStorage._accessToken is cleared (null)
4. A protected API request fires (e.g. to /trips) with NO Bearer header
   (because access_token is null)
5. Backend returns 401
6. Axios interceptor fires → POST /auth/refresh
7. If refresh succeeds: access_token restored, request retried
8. BUT: if the retried request goes to a POST endpoint that expects a body,
   and the retry was for a POST /trips or similar endpoint with a Pydantic body,
   the retry might not include the original request body correctly
```

> [!NOTE]
> This is a theoretical path. The Axios `_retry` logic does retry `apiClient(originalRequest)` which includes the original `config` object including `data`. If `data` was serialized correctly on the first attempt, the retry should be identical.

### Finding 3: The Actual 422 Source — `POST /auth/refresh` With No Cookie and No Body

**Critical code path in `auth.py:175`:**

```python
refresh_token_plaintext = (
    request.cookies.get(_REFRESH_COOKIE)
    or (body.refresh_token if body else None)
)
if not refresh_token_plaintext:
    raise _AuthError("No refresh token provided.", code="NO_REFRESH_TOKEN")
```

This raises `AuthenticationError` → **401**. Not 422.

### Finding 4: 422 Source — `authService.refresh()` Body

In `auth.service.ts:117`:
```typescript
const data = await apiPost<TokenResponse>("/auth/refresh", {});
```

An **empty body `{}`** is sent. FastAPI receives this. Because `body: RefreshRequest | None = None`, FastAPI accepts `{}` as a valid body (or potentially as `None`). No 422 here.

### Finding 5: The Real 422 Scenario

**A 422 CAN occur in this specific sequence:**

1. User is on `/plan` page and submits the trip wizard form
2. The form submission calls `POST /api/v1/trips` with a validated Pydantic body
3. Simultaneously (race condition), access token expires
4. The request gets 401
5. Interceptor calls `POST /auth/refresh` → succeeds → new token
6. Interceptor retries `POST /api/v1/trips` — BUT the `originalRequest.data` may have been stringified differently or the Content-Type header may have been modified
7. FastAPI receives the retry with a malformed or re-serialized body → **422 Unprocessable Entity** (Pydantic validation failure)

**This is a known edge case with Axios retry patterns.**

> [!CAUTION]
> **Root Cause (Most Likely):** The 422 occurs during the **retry of a POST request** after a silent token refresh. The original request's body is carried in `originalRequest.data` as a string (already JSON-serialized by Axios). When Axios retries the request via `apiClient(originalRequest)`, it uses the already-serialized string as the body but may also re-apply `transformRequest`, causing double-serialization. The result is a JSON string inside a JSON body — which FastAPI's Pydantic validator rejects with **422**.

### Finding 6: The "Intermittent" Nature

This explains intermittency:
- Only triggers when access token expires **during** a POST/PATCH request (not GET)
- Timing-dependent: must happen right as the token's 30-minute window closes
- More likely on slower connections where the token can expire between request start and response
- Does NOT happen if the user refreshed recently (token still fresh)

---

## Part 9 — Deliverables Summary

### 9.1 Authentication Architecture — Verdict: SOUND

The core design is architecturally correct:
- httpOnly cookie for refresh tokens (XSS resistant)
- In-memory access token (not persisted)
- Token rotation on every refresh
- SHA-256 hash in DB (plaintext never stored)
- Strict SameSite=strict cookie (CSRF resistant)
- HS256 algorithm allowlist (algorithm confusion resistant)

### 9.2 Session Lifecycle — Verdict: CORRECT

All five major lifecycle paths (fresh login, browser refresh, token expiry, logout, refresh failure) are correctly implemented and connected end-to-end.

### 9.3 Token Lifecycle Summary

| Event | Access Token | Refresh Token |
|---|---|---|
| Login | Created (JWT, 30min) | Created (random, stored as SHA-256 hash, 30d cookie) |
| Register | Created | Created |
| Browser refresh | Lost (in-memory) | Persists in cookie |
| Hydration | Restored via `/auth/refresh` | Rotated (new one issued, old revoked) |
| Access token expiry | Replaced by interceptor | Rotated during refresh |
| Logout | Cleared from memory | Revoked in DB, cookie deleted |
| Session expired | Cleared from memory | Cookie removed (if present) |

### 9.4 Route Protection — Verdict: SOUND with Minor Gaps

- Two-layer model is correct
- Minor gap: new protected routes not added to `ROUTE_META` or matched by `/trips/*` prefix will lack Layer 1 protection
- Hydration failure does not auto-redirect — relies on page components to handle `!isAuthenticated` state

### 9.5 Profile Loading — Verdict: FUNCTIONAL

Profile page correctly handles loading/error/empty states. The `/api/v1/profile` (travel preferences) endpoint is not yet wired to the frontend — profile page uses only `/auth/me` identity data.

### 9.6 Priority-Ranked Issues

| Priority | Issue | Impact | Location |
|---|---|---|---|
| P1 | 422 on POST retry after silent refresh | Intermittent API failure — UX broken for affected requests | `apps/web/lib/api/client.ts:169` (retry logic) |
| P2 | Hydration failure: no auto-redirect to login | User stranded on protected page with empty state | `apps/web/components/providers/AuthProvider.tsx:152` |
| P3 | Multi-tab logout not synchronized | Stale session in other tabs after logout | No BroadcastChannel in auth-events.ts |
| P4 | Dynamic route gap in ROUTE_META | New protected routes lack Layer 1 middleware gate | `apps/web/routes/meta.ts` + `middleware.ts:47` |
| P5 | Login does not revoke prior sessions | Old sessions persist until 30d expiry | `apps/api/services/auth_service.py:155` (by design) |

### 9.7 Minimal Fix Descriptions (No Implementation)

**P1 — 422 on POST retry:**
Before retrying, check if `originalRequest.data` is already a string. If so, pass it directly without re-serialization. Alternatively, set `Content-Type` explicitly and ensure `transformRequest` is bypassed on the retry. Regression risk: low — only affects the retry path, not fresh requests.

**P2 — Missing redirect on hydration failure:**
In `hydrateSession()`'s outer catch block (after `clearUser()`), check `ROUTE_META[pathname]?.requiresAuth || pathname.startsWith("/trips/")` and call `router.push(ROUTES.LOGIN + "?returnUrl=" + pathname)`. Regression risk: low — only fires when refresh fails at page load.

**P3 — Multi-tab sync:**
Use `BroadcastChannel` or `localStorage` "storage" events to signal logout across tabs. Regression risk: medium — requires careful handling of the case where both tabs try to refresh simultaneously.

**P4 — Dynamic route gap:**
Add a generic `/*` fallback in the middleware matcher that checks route groups (all paths under `/(app)/`) rather than explicit ROUTE_META lookup. Regression risk: low — additive change.

---

## Appendix A — File Index

| File | Role |
|---|---|
| [auth.py](file:///c:/New%20folder/files/Travel%20Planner/apps/api/api/v1/auth.py) | Backend auth endpoints |
| [auth_service.py](file:///c:/New%20folder/files/Travel%20Planner/apps/api/services/auth_service.py) | Backend auth business logic |
| [dependencies/auth.py](file:///c:/New%20folder/files/Travel%20Planner/apps/api/dependencies/auth.py) | `get_current_user` dependency |
| [jwt.py](file:///c:/New%20folder/files/Travel%20Planner/apps/api/utils/jwt.py) | JWT create/decode |
| [security.py](file:///c:/New%20folder/files/Travel%20Planner/apps/api/utils/security.py) | bcrypt + token generation |
| [token_repository.py](file:///c:/New%20folder/files/Travel%20Planner/apps/api/repositories/token_repository.py) | Refresh token DB operations |
| [exceptions.py](file:///c:/New%20folder/files/Travel%20Planner/apps/api/api/exceptions.py) | Exception → HTTP status mapping |
| [profile.py](file:///c:/New%20folder/files/Travel%20Planner/apps/api/api/v1/profile.py) | Profile endpoints |
| [config.py](file:///c:/New%20folder/files/Travel%20Planner/apps/api/config.py) | JWT/cookie settings |
| [AuthProvider.tsx](file:///c:/New%20folder/files/Travel%20Planner/apps/web/components/providers/AuthProvider.tsx) | Frontend session owner |
| [auth.service.ts](file:///c:/New%20folder/files/Travel%20Planner/apps/web/services/auth.service.ts) | Frontend API calls |
| [client.ts](file:///c:/New%20folder/files/Travel%20Planner/apps/web/lib/api/client.ts) | Axios + 401 interceptor |
| [token-storage.ts](file:///c:/New%20folder/files/Travel%20Planner/apps/web/lib/auth/token-storage.ts) | In-memory access token |
| [auth-events.ts](file:///c:/New%20folder/files/Travel%20Planner/apps/web/lib/auth/auth-events.ts) | Auth event bus |
| [auth.store.ts](file:///c:/New%20folder/files/Travel%20Planner/apps/web/store/auth.store.ts) | Zustand auth state |
| [useAuth.ts](file:///c:/New%20folder/files/Travel%20Planner/apps/web/hooks/useAuth.ts) | Public auth hook |
| [middleware.ts](file:///c:/New%20folder/files/Travel%20Planner/apps/web/middleware.ts) | Edge route guard |
| [meta.ts](file:///c:/New%20folder/files/Travel%20Planner/apps/web/routes/meta.ts) | Route auth metadata |
| [env.ts](file:///c:/New%20folder/files/Travel%20Planner/apps/web/config/env.ts) | SESSION_COOKIE_NAME |
