/**
 * token-storage.test.ts — In-memory access token store tests.
 *
 * Verifies:
 *   - Initial state: getAccessToken() returns null
 *   - setAccessToken() stores the token
 *   - getAccessToken() retrieves the stored token
 *   - clearAccessToken() nullifies the stored token
 *   - hasAccessToken() reflects current state correctly
 *
 * Each test resets state by calling clearAccessToken() in beforeEach
 * because tokenStorage is a module singleton.
 */

import { describe, it, expect, beforeEach } from "vitest";
import { tokenStorage } from "@/lib/auth/token-storage";

const FAKE_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.test";

describe("tokenStorage — initial state", () => {
  beforeEach(() => {
    tokenStorage.clearAccessToken();
  });

  it("getAccessToken() returns null when no token is stored", () => {
    expect(tokenStorage.getAccessToken()).toBeNull();
  });

  it("hasAccessToken() returns false when no token is stored", () => {
    expect(tokenStorage.hasAccessToken()).toBe(false);
  });
});

describe("tokenStorage — setAccessToken", () => {
  beforeEach(() => {
    tokenStorage.clearAccessToken();
  });

  it("stores the token", () => {
    tokenStorage.setAccessToken(FAKE_TOKEN);
    expect(tokenStorage.getAccessToken()).toBe(FAKE_TOKEN);
  });

  it("hasAccessToken() returns true after set", () => {
    tokenStorage.setAccessToken(FAKE_TOKEN);
    expect(tokenStorage.hasAccessToken()).toBe(true);
  });

  it("replaces the token on a second call", () => {
    tokenStorage.setAccessToken("old-token");
    tokenStorage.setAccessToken("new-token");
    expect(tokenStorage.getAccessToken()).toBe("new-token");
  });
});

describe("tokenStorage — clearAccessToken", () => {
  beforeEach(() => {
    tokenStorage.setAccessToken(FAKE_TOKEN);
  });

  it("sets the stored token to null", () => {
    tokenStorage.clearAccessToken();
    expect(tokenStorage.getAccessToken()).toBeNull();
  });

  it("hasAccessToken() returns false after clear", () => {
    tokenStorage.clearAccessToken();
    expect(tokenStorage.hasAccessToken()).toBe(false);
  });

  it("is safe to call when no token is stored (idempotent)", () => {
    tokenStorage.clearAccessToken();
    expect(() => tokenStorage.clearAccessToken()).not.toThrow();
    expect(tokenStorage.getAccessToken()).toBeNull();
  });
});
