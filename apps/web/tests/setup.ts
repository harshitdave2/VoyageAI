/**
 * Vitest test setup.
 *
 * This file runs before each test file. Use it to:
 * - Extend expect() with DOM matchers (@testing-library/jest-dom)
 * - Set up global mocks (fetch, IntersectionObserver, etc.)
 * - Configure testing-library render defaults
 *
 * Keep this file focused on global setup. Test-specific setup belongs
 * in the test file or a co-located helpers file.
 */

/// <reference types="vitest/globals" />
import "@testing-library/jest-dom";


// Mock next/navigation so tests don't fail when components use
// useRouter, usePathname, etc.
// Phase 2+: Expand this mock when auth redirects use the router.
vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: vi.fn(),
    replace: vi.fn(),
    prefetch: vi.fn(),
    back: vi.fn(),
  }),
  usePathname: () => "/",
  useSearchParams: () => new URLSearchParams(),
}));
