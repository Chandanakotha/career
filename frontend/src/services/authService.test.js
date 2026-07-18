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

  describe("verifyEmail", () => {
    it("sends the email and code", async () => {
      globalThis.fetch.mockResolvedValue(mockResponse({ access_token: "tok" }));

      await authService.verifyEmail("a@b.com", "123456");

      const [url, options] = globalThis.fetch.mock.calls[0];
      expect(url).toContain("/api/auth/verify-email");
      expect(JSON.parse(options.body)).toEqual({ email: "a@b.com", code: "123456" });
    });

    it("propagates the 400 the backend now returns for a verified account", async () => {
      // Backend behaviour changed in Stage 16: /verify-email no longer hands back
      // a token for an already-verified address. The UI must show the error
      // rather than treat a missing token as success.
      globalThis.fetch.mockResolvedValue(
        mockResponse(
          { detail: "Email address is already verified. Please log in." },
          { ok: false, status: 400 },
        ),
      );

      await expect(authService.verifyEmail("a@b.com", "000000")).rejects.toThrow(
        /already verified/i,
      );
    });
  });
});
