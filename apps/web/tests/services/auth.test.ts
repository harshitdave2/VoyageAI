/**
 * auth.test.ts — authService unit tests.
 *
 * authService delegates all HTTP to apiPost/apiGet from @/lib/api.
 * We mock those helpers so tests are pure unit tests — no HTTP, no jsdom.
 *
 * Verifies:
 *   login   — calls apiPost, stores access token, returns TokenResponse
 *   register — calls apiPost, stores access token, returns RegisterResponse
 *   logout  — calls apiPost; always clears token even on failure
 *   refresh — calls apiPost, stores new access token, returns TokenResponse
 *   me      — calls apiGet, returns UserResponse; returns null on any error
 */

import { describe, it, expect, vi, beforeEach } from "vitest";

// ---------------------------------------------------------------------------
// Mock the API layer before importing authService
// ---------------------------------------------------------------------------

vi.mock("@/lib/api", () => ({
  apiGet: vi.fn(),
  apiPost: vi.fn(),
  isApiError: vi.fn(),
}));

import { apiGet, apiPost, isApiError } from "@/lib/api";
import { authService } from "@/services/auth.service";
import { tokenStorage } from "@/lib/auth/token-storage";

// ---------------------------------------------------------------------------
// Fixtures
// ---------------------------------------------------------------------------

const FAKE_TOKEN_RESPONSE = {
  access_token: "access-abc123",
  refresh_token: "refresh-xyz789",
  token_type: "bearer" as const,
  expires_in: 1800,
};

const FAKE_USER = {
  id: "u-1",
  email: "alice@example.com",
  full_name: "Alice",
  avatar_url: null,
  role: "user",
  is_verified: true,
  created_at: "2026-01-01T00:00:00Z",
};

const FAKE_REGISTER_RESPONSE = {
  user: FAKE_USER,
  ...FAKE_TOKEN_RESPONSE,
};

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------

beforeEach(() => {
  vi.clearAllMocks();
  tokenStorage.clearAccessToken();
});

describe("authService.login", () => {
  it("calls POST /auth/login with credentials", async () => {
    vi.mocked(apiPost).mockResolvedValue(FAKE_TOKEN_RESPONSE);

    await authService.login({ email: "alice@example.com", password: "Pass1234" });

    expect(apiPost).toHaveBeenCalledWith("/auth/login", {
      email: "alice@example.com",
      password: "Pass1234",
    });
  });

  it("stores the access token in memory", async () => {
    vi.mocked(apiPost).mockResolvedValue(FAKE_TOKEN_RESPONSE);

    await authService.login({ email: "alice@example.com", password: "Pass1234" });

    expect(tokenStorage.getAccessToken()).toBe("access-abc123");
  });

  it("returns the full TokenResponse", async () => {
    vi.mocked(apiPost).mockResolvedValue(FAKE_TOKEN_RESPONSE);

    const result = await authService.login({
      email: "alice@example.com",
      password: "Pass1234",
    });

    expect(result).toEqual(FAKE_TOKEN_RESPONSE);
  });

  it("propagates errors from apiPost", async () => {
    const error = new Error("invalid credentials");
    vi.mocked(apiPost).mockRejectedValue(error);

    await expect(
      authService.login({ email: "alice@example.com", password: "wrong" }),
    ).rejects.toThrow("invalid credentials");
  });
});

describe("authService.register", () => {
  it("calls POST /auth/register with registration data", async () => {
    vi.mocked(apiPost).mockResolvedValue(FAKE_REGISTER_RESPONSE);

    await authService.register({
      email: "alice@example.com",
      password: "Pass1234",
      full_name: "Alice",
    });

    expect(apiPost).toHaveBeenCalledWith("/auth/register", {
      email: "alice@example.com",
      password: "Pass1234",
      full_name: "Alice",
    });
  });

  it("stores the access token from the register response", async () => {
    vi.mocked(apiPost).mockResolvedValue(FAKE_REGISTER_RESPONSE);

    await authService.register({
      email: "alice@example.com",
      password: "Pass1234",
      full_name: "Alice",
    });

    expect(tokenStorage.getAccessToken()).toBe("access-abc123");
  });

  it("returns the full RegisterResponse", async () => {
    vi.mocked(apiPost).mockResolvedValue(FAKE_REGISTER_RESPONSE);

    const result = await authService.register({
      email: "alice@example.com",
      password: "Pass1234",
      full_name: "Alice",
    });

    expect(result).toEqual(FAKE_REGISTER_RESPONSE);
  });
});

describe("authService.logout", () => {
  it("calls POST /auth/logout", async () => {
    vi.mocked(apiPost).mockResolvedValue(undefined);
    tokenStorage.setAccessToken("some-token");

    await authService.logout();

    expect(apiPost).toHaveBeenCalledWith("/auth/logout", {});
  });

  it("clears the access token on success", async () => {
    vi.mocked(apiPost).mockResolvedValue(undefined);
    tokenStorage.setAccessToken("some-token");

    await authService.logout();

    expect(tokenStorage.getAccessToken()).toBeNull();
  });

  it("clears the access token even if the network call fails", async () => {
    vi.mocked(apiPost).mockRejectedValue(new Error("network error"));
    tokenStorage.setAccessToken("some-token");

    // Should not throw (logged out locally regardless).
    await authService.logout();

    expect(tokenStorage.getAccessToken()).toBeNull();
  });
});

describe("authService.refresh", () => {
  it("calls POST /auth/refresh with empty body", async () => {
    vi.mocked(apiPost).mockResolvedValue(FAKE_TOKEN_RESPONSE);

    await authService.refresh();

    expect(apiPost).toHaveBeenCalledWith("/auth/refresh", {});
  });

  it("stores the new access token in memory", async () => {
    vi.mocked(apiPost).mockResolvedValue(FAKE_TOKEN_RESPONSE);

    await authService.refresh();

    expect(tokenStorage.getAccessToken()).toBe("access-abc123");
  });

  it("returns the full TokenResponse", async () => {
    vi.mocked(apiPost).mockResolvedValue(FAKE_TOKEN_RESPONSE);

    const result = await authService.refresh();

    expect(result).toEqual(FAKE_TOKEN_RESPONSE);
  });

  it("propagates the error on refresh failure", async () => {
    vi.mocked(apiPost).mockRejectedValue(new Error("401"));

    await expect(authService.refresh()).rejects.toThrow("401");
  });
});

describe("authService.me", () => {
  it("calls GET /auth/me", async () => {
    vi.mocked(apiGet).mockResolvedValue(FAKE_USER);

    await authService.me();

    expect(apiGet).toHaveBeenCalledWith("/auth/me");
  });

  it("returns the UserResponse on success", async () => {
    vi.mocked(apiGet).mockResolvedValue(FAKE_USER);

    const result = await authService.me();

    expect(result).toEqual(FAKE_USER);
  });

  it("returns null on 401 unauthorized", async () => {
    const error = new Error("401");
    (error as any).code = "unauthorized";
    vi.mocked(apiGet).mockRejectedValue(error);
    vi.mocked(isApiError).mockReturnValue(true);

    const result = await authService.me();

    expect(result).toBeNull();
  });

  it("throws on non-401 errors", async () => {
    const error = new Error("Network Error");
    vi.mocked(apiGet).mockRejectedValue(error);
    vi.mocked(isApiError).mockReturnValue(false);

    await expect(authService.me()).rejects.toThrow("Network Error");
  });
});
