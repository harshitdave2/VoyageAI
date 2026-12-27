# VoyageAI Design System

> **Phase 9C** — Established June 2026.
> All UI work in Phase 9D onward must follow this document.

---

## 1. Color System

### Palette → Semantic Role → Component

```
Raw palette (tailwind.config.ts)
       ↓
Semantic CSS variables (globals.css :root)
       ↓
Component utility classes (Tailwind + globals.css @layer components)
```

### Raw Palette

| Token | Scale | Usage |
|-------|-------|-------|
| `brand` | 50–950 | Primary UI chrome, CTAs, focus rings |
| `accent` | 300–600 | Highlights, streamed content, secondary CTAs |
| `surface` | 50–950 | Page, card, input backgrounds |
| `success` | 300–900 | Saved state, confirmation, healthy metrics |
| `warning` | 300–900 | Caution, budget near-limit, expiry |
| `danger` | 300–900 | Errors, destructive actions |

### Semantic CSS Variables

```css
/* Backgrounds */
--color-background:       surface.950   /* Page background */
--color-surface:          surface.900   /* Card, panel */
--color-surface-raised:   surface.800   /* Elevated card, input */
--color-surface-hover:    surface.700   /* Hover on surface */

/* Borders */
--color-border:           surface.800
--color-border-subtle:    rgba(255,255,255,0.06)

/* Text */
--color-text-primary:     slate.100     /* Headings, labels */
--color-text-secondary:   slate.300     /* Body text */
--color-text-muted:       slate.400     /* Helper text, descriptions */
--color-text-disabled:    slate.600     /* Disabled states */

/* Brand */
--color-brand-primary:    brand.500
--color-brand-hover:      brand.400
--color-accent:           accent.400

/* Feedback */
--color-success:          success.500
--color-warning:          warning.500
--color-danger:           danger.500
```

### Usage Examples

```tsx
// ✅ Correct — use design token classes
<p className="text-slate-400">Helper text</p>
<div className="bg-surface-900 border border-white/5">Card</div>
<span className="text-brand-400">Active link</span>

// ❌ Wrong — ad-hoc arbitrary values
<p className="text-[#94a3b8]">Helper text</p>
<div className="bg-[#0f172a]">Card</div>
```

---

## 2. Typography Scale

| Role | Size | Weight | Class |
|------|------|--------|-------|
| Display | `text-6xl` / `text-7xl` | `font-bold` | Hero headings |
| H1 | `text-2xl` | `font-bold` | Page titles |
| H2 | `text-lg` / `text-base` | `font-semibold` | Section headings |
| H3 | `text-sm` | `font-semibold` | Card titles |
| Body | `text-sm` | `font-normal` | General content |
| Caption | `text-xs` | `font-medium` | Labels, badges, helper text |

**Font:** Inter (loaded via `next/font/google`, variable `--font-inter`)

**Text gradient for emphasis:**
```tsx
<h1>Plan your <span className="text-gradient">Indian journey</span></h1>
```

---

## 3. Spacing Scale

Standard Tailwind scale applies. Shell-specific tokens:

| Token | Value | Usage |
|-------|-------|-------|
| `w-sidebar` | 240px | Desktop sidebar expanded |
| `w-sidebar-rail` | 64px | Desktop sidebar collapsed (icon-only) |
| `h-topnav` | 56px | Desktop top nav height |
| `h-bottomnav` | 60px | Mobile bottom nav height |

**Content padding:**
- Mobile: `px-4 py-6`
- Tablet: `md:px-6`
- Desktop: `lg:px-8`

---

## 4. Border Radius Scale

| Class | Value | Usage |
|-------|-------|-------|
| `rounded-lg` | 8px | Inputs, buttons, tags |
| `rounded-xl` | 12px | Buttons (large), dropdowns |
| `rounded-2xl` | 16px | Cards, panels |
| `rounded-3xl` | 24px | Modal dialogs |
| `rounded-full` | 9999px | Avatars, chips, progress |

---

## 5. Shadow / Elevation Scale

| Class | Usage |
|-------|-------|
| `shadow-elevation-1` | Slight lift — buttons, chips |
| `shadow-elevation-2` | Cards, dropdowns |
| `shadow-elevation-3` | Modals, floating panels |
| `shadow-brand-glow` | Logo mark, featured cards |

---

## 6. Component Library

### Form Components

| Component | Location | Key Props |
|-----------|----------|-----------|
| `Input` | `components/common/Input` | `label`, `error`, `helperText`, `isLoading`, `forwardRef` |
| `Textarea` | `components/ui/Textarea` | Same as Input + `autoResize` |
| `PasswordInput` | `components/ui/PasswordInput` | Wraps Input, adds show/hide toggle |
| `SearchInput` | `components/ui/SearchInput` | Prefix icon, `onClear` callback |
| `Select` | `components/ui/Select` | `options[]`, same label/error API |
| `MultiSelect` | `components/ui/MultiSelect` | `value[]`, `onChange`, chip display, keyboard nav |
| `Checkbox` | `components/ui/Checkbox` | `indeterminate`, label, description |
| `RadioGroup` | `components/ui/RadioGroup` | `options[]`, vertical/horizontal |
| `Switch` | `components/ui/Switch` | `button[role="switch"]`, animated thumb |

### Action Components

| Component | Location | Key Props |
|-----------|----------|-----------|
| `Button` | `components/ui/Button` | `variant` (primary/secondary/ghost/danger/success/link), `size` (xs/sm/md/lg), `isLoading`, `iconLeft`, `iconRight`, `fullWidth` |

### Display Components

| Component | Location | Notes |
|-----------|----------|-------|
| `Card` | `components/common/Card` | `variant` (default/glass/ghost/elevated), `interactive`, `Card.Header` / `Card.Body` / `Card.Footer` |
| `Alert` | `components/common/Alert` | info/success/warning/error variants |
| `EmptyState` | `components/ui/EmptyState` | default/dashed variants, icon/title/description/action |
| `Skeleton` | `components/ui/Skeleton` | `SkeletonText`, `SkeletonAvatar` |

### Notification Components

| Component | Location | Notes |
|-----------|----------|-------|
| `Toaster` | `components/ui/Toaster` | Mount once in AppShell. Reads from `useToastStore` |
| `useToast` | `hooks/useToast` | `toast.success()`, `toast.error()`, `toast.warning()`, `toast.info()` |
| `useToastStore` | `store/toast.store` | Direct store access for non-component code |

### Loading States

| Component | Usage |
|-----------|-------|
| `PageSkeleton` | Full page Suspense fallback |
| `CardSkeleton` | Trip card list loading |
| `WizardSkeleton` | Phase 9G wizard loading |

### Error States

| Component | Usage |
|-----------|-------|
| `ErrorState` | Centered error with retry action (error boundary fallback) |
| `RetryState` | Compact inline retry with callback |
| `NotFoundState` | 404-style missing resource |

---

## 7. Navigation Components

| Component | Location | Notes |
|-----------|----------|-------|
| `Breadcrumb` | `components/nav/Breadcrumb` | `items: [{label, href?}]`, current page aria-current |
| `Tabs` | `components/nav/Tabs` | Compound: `<Tabs>`, `<Tabs.List>`, `<Tabs.Tab>`, `<Tabs.Panel>`. Keyboard nav |
| `Stepper` | `components/nav/Stepper` | 5 states: pending/active/complete/error/processing. Horizontal + vertical |

---

## 8. Travel Components

| Component | Location | Notes |
|-----------|----------|-------|
| `BudgetSelector` | `components/travel/BudgetSelector` | Presets (₹10K–₹1L), slider, manual entry, INR formatting |
| `TravelStyleChip` | `components/travel/TravelStyleChip` | `role="checkbox"`, emoji, selected state |
| `TagSelector` | `components/travel/TagSelector` | Multi-chip picker, max-selection limit |
| `FeatureCard` | `components/travel/FeatureCard` | Marketing card with icon + accent color |

---

## 9. Shell Architecture

### Component Hierarchy

```
app/(app)/layout.tsx          ← Server Component (metadata only)
└── AppShell                  ← "use client" — composes the shell
    ├── Sidebar               ← Desktop only (hidden md:flex)
    │   ├── Logo
    │   ├── NavItems (Dashboard, Plan, Profile)
    │   └── UserMenu
    ├── MobileSidebar         ← Drawer (hidden on md+)
    │   └── Same nav items
    ├── MobileHeader          ← md:hidden sticky top bar
    │   ├── Hamburger → toggleSidebar()
    │   ├── Logo
    │   └── Avatar → /profile
    ├── main                  ← Scrollable content area
    │   └── {children}        ← Page content
    ├── BottomNav             ← md:hidden fixed bottom tab bar
    └── Toaster               ← Global notifications
```

### Responsive Strategy

| Breakpoint | Sidebar | Top Bar | Bottom Nav |
|------------|---------|---------|------------|
| `< md` (mobile) | Hidden (drawer via hamburger) | Visible `MobileHeader` | Visible `BottomNav` |
| `md+` (tablet/desktop) | Persistent 240px or 64px rail | Hidden | Hidden |

### Sidebar State

Controlled via `useUiStore`:
- `sidebarOpen: boolean` — mobile drawer open/closed
- `sidebarCollapsed: boolean` — desktop rail collapsed/expanded

```tsx
const { toggleSidebar, toggleSidebarCollapsed } = useUiStore();
```

---

## 10. Import Paths

```typescript
// ✅ Correct import paths
import { Button }          from "@/components/ui";
import { Input, Card }     from "@/components/common";
import { Tabs, Stepper }   from "@/components/nav";
import { BudgetSelector }  from "@/components/travel";
import { AppShell }        from "@/components/shell";
import { useToast }        from "@/hooks";
import { useToastStore }   from "@/store";
```

---

## 11. Accessibility Standards

Every component in this system follows:

| Standard | Implementation |
|----------|----------------|
| Focus ring | `focus-visible:ring-2 focus-visible:ring-brand-500 focus-visible:ring-offset-2` on all interactive elements |
| Colour contrast | All text meets WCAG AA on dark backgrounds |
| Screen reader labels | `aria-label`, `aria-labelledby`, `aria-describedby` on all inputs |
| Keyboard nav | Tab order logical; arrow keys for Tabs/MultiSelect; Escape closes dropdowns |
| Role semantics | `role="switch"`, `role="checkbox"`, `role="tablist"`, `role="tab"`, `role="tabpanel"`, `role="alert"` |
| Live regions | `aria-live="polite"` on Toaster; `aria-live="assertive"` on errors |
| Hidden decorative | `aria-hidden="true"` on all emoji, SVG icons, and skeletons |

---

## 12. Phase Roadmap

| Phase | Design System Impact |
|-------|---------------------|
| **9C** ✅ | Design tokens, component library, shell, travel components, nav components |
| **9D** | Use `Card`, `CardSkeleton`, `EmptyState` in trip list; wire `useToast` for CRUD feedback |
| **9E** | Use `BudgetSelector`, `TagSelector`, `TravelStyleChip`, `Stepper` in wizard |
| **9G** | Wire `RadioGroup`, `MultiSelect` in preference builder; use `WizardSkeleton` |
| **9H** | Stream content into components; use `RetryState` for SSE errors |
