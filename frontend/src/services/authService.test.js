import { beforeEach, describe, expect, it } from "vitest";

import authService from "./authService";

const mockResponse = (body, { ok = true, status = 200 } = {}) => ({
  ok,
  status,
  json: async () => body,
});

describe("authService", () => {
  beforeEach(() => {
    globalThis.fetch.mockReset();
  });

  describe("login", () => {
    it("posts credentials and returns the token payload", async () => {
      globalThis.fetch.mockResolvedValue(
        mockResponse({ access_token: "tok", user: { email: "a@b.com" } }),
      );

      const result = await authService.login("a@b.com", "secret123");

      expect(result.access_token).toBe("tok");
      const [url, options] = globalThis.fetch.mock.calls[0];
      expect(url).toContain("/api/auth/login");
      expect(options.method).toBe("POST");
      expect(JSON.parse(options.body)).toEqual({
        email: "a@b.com",
        password: "secret123",
      });
    });

    it("surfaces the API's detail message on failure", async () => {
      globalThis.fetch.mockResolvedValue(
        mockResponse({ detail: "Incorrect email or password." }, { ok: false, status: 401 }),
      );

      await expect(authService.login("a@b.com", "wrong")).rejects.toThrow(
        "Incorrect email or password.",
      );
    });

    it("falls back to a generic message when the body has no detail", async () => {
      globalThis.fetch.mockResolvedValue(mockResponse({}, { ok: false, status: 500 }));
      await expect(authService.login("a@b.com", "x")).rejects.toThrow(/something went wrong/i);
    });

    it("does not throw on a non-JSON error body", async () => {
      // A 502 from a proxy returns HTML, not JSON. The service must still produce
      // a usable Error rather than a JSON parse failure the UI can't render.
      globalThis.fetch.mockResolvedValue({
        ok: false,
        status: 502,
        json: async () => {
          throw new SyntaxError("Unexpected token < in JSON");
        },
      });

      await expect(authService.login("a@b.com", "x")).rejects.toThrow(/something went wrong/i);
    });
  });

  describe("signup", () => {
    it("maps fullName onto the API's full_name field", async () => {
      globalThis.fetch.mockResolvedValue(mockResponse({ id: 1 }));

      await authService.signup("Ada Lovelace", "ada@example.com", "secret123");

      const body = JSON.parse(globalThis.fetch.mock.calls[0][1].body);
      expect(body.full_name).toBe("Ada Lovelace");
      expect(body).not.toHaveProperty("fullName");
    });
  });

  describe("recovery-code password reset", () => {
    it("verifyRecoveryCode posts email + recovery_code", async () => {
      globalThis.fetch.mockResolvedValue(mockResponse({ reset_token: "rt" }));

      const result = await authService.verifyRecoveryCode("a@b.com", "AAAA-BBBB-CCCC-DDDD");

      expect(result.reset_token).toBe("rt");
      const [url, options] = globalThis.fetch.mock.calls[0];
      expect(url).toContain("/api/auth/recovery/verify");
      expect(JSON.parse(options.body)).toEqual({
        email: "a@b.com",
        recovery_code: "AAAA-BBBB-CCCC-DDDD",
      });
    });

    it("resetPasswordWithRecovery posts reset_token + new_password", async () => {
      globalThis.fetch.mockResolvedValue(mockResponse({ recovery_code: "NEW-CODE" }));

      const result = await authService.resetPasswordWithRecovery("rt", "brand-new-1");

      expect(result.recovery_code).toBe("NEW-CODE");
      const [url, options] = globalThis.fetch.mock.calls[0];
      expect(url).toContain("/api/auth/recovery/reset");
      expect(JSON.parse(options.body)).toEqual({
        reset_token: "rt",
        new_password: "brand-new-1",
      });
    });

    it("surfaces the generic error on a wrong recovery code", async () => {
      globalThis.fetch.mockResolvedValue(
        mockResponse({ detail: "Invalid email or recovery code." }, { ok: false, status: 400 }),
      );
      await expect(
        authService.verifyRecoveryCode("a@b.com", "WRONG"),
      ).rejects.toThrow(/invalid email or recovery code/i);
    });

    it("regenerateRecoveryCode sends the bearer token", async () => {
      globalThis.fetch.mockResolvedValue(mockResponse({ recovery_code: "X" }));

      await authService.regenerateRecoveryCode("my-jwt");

      const [url, options] = globalThis.fetch.mock.calls[0];
      expect(url).toContain("/api/auth/recovery/regenerate");
      expect(options.method).toBe("POST");
      expect(options.headers.Authorization).toBe("Bearer my-jwt");
    });
  });

});
