import { afterEach, describe, expect, it, vi } from "vitest";

import { POST } from "./route";

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

describe("auth API forwarding", () => {
  it("forwards login requests to the matching backend endpoint", async () => {
    vi.stubEnv("BACKEND_URL", "http://backend.test:8000");
    const fetchMock = vi.fn<typeof fetch>().mockResolvedValue(
      new Response(JSON.stringify({ status: "ok" }), {
        status: 200,
        headers: { "content-type": "application/json" },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    const request = new Request("http://frontend.test/api/auth/login", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ email: "user@example.com", password: "correct horse" }),
    });
    const response = await POST(request, { params: Promise.resolve({ authPath: ["login"] }) });

    expect(response.status).toBe(200);
    expect(await response.json()).toEqual({ status: "ok" });
    const [target, init] = fetchMock.mock.calls[0] ?? [];
    expect(String(target)).toBe("http://backend.test:8000/auth/login");
    expect(init?.method).toBe("POST");
    expect(init?.body).toBe(JSON.stringify({ email: "user@example.com", password: "correct horse" }));
  });

  it("forwards registration requests to the matching backend endpoint", async () => {
    vi.stubEnv("BACKEND_URL", "http://backend.test:8000");
    const fetchMock = vi.fn<typeof fetch>().mockResolvedValue(
      new Response(JSON.stringify({ id: "user-id", email: "user@example.com" }), {
        status: 201,
        headers: { "content-type": "application/json" },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);
    const body = JSON.stringify({ email: "user@example.com", password: "correct horse" });
    const request = new Request("http://frontend.test/api/auth/register", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body,
    });

    const response = await POST(request, { params: Promise.resolve({ authPath: ["register"] }) });

    expect(response.status).toBe(201);
    expect(String(fetchMock.mock.calls[0]?.[0])).toBe("http://backend.test:8000/auth/register");
    expect(fetchMock.mock.calls[0]?.[1]?.body).toBe(body);
    expect(await response.json()).toEqual({ id: "user-id", email: "user@example.com" });
  });

  it("preserves backend client errors", async () => {
    vi.stubEnv("BACKEND_URL", "http://backend.test:8000");
    vi.stubGlobal(
      "fetch",
      vi.fn<typeof fetch>().mockResolvedValue(
        new Response(JSON.stringify({ detail: "Invalid credentials" }), {
          status: 401,
          headers: { "content-type": "application/json" },
        }),
      ),
    );

    const request = new Request("http://frontend.test/api/auth/login", { method: "POST", body: "{}" });
    const response = await POST(request, { params: Promise.resolve({ authPath: ["login"] }) });

    expect(response.status).toBe(401);
    expect(await response.json()).toEqual({ detail: "Invalid credentials" });
  });

  it("preserves backend server errors without exposing transport details", async () => {
    vi.stubEnv("BACKEND_URL", "http://backend.test:8000");
    vi.stubGlobal(
      "fetch",
      vi.fn<typeof fetch>().mockResolvedValue(
        new Response(JSON.stringify({ detail: "Internal Server Error" }), {
          status: 500,
          headers: { "content-type": "application/json" },
        }),
      ),
    );

    const request = new Request("http://frontend.test/api/auth/login", { method: "POST", body: "{}" });
    const response = await POST(request, { params: Promise.resolve({ authPath: ["login"] }) });

    expect(response.status).toBe(500);
    expect(await response.json()).toEqual({ detail: "Internal Server Error" });
  });

  it("removes submitted values from FastAPI validation responses", async () => {
    vi.stubEnv("BACKEND_URL", "http://backend.test:8000");
    const rejectedPassword = "rejected-password-secret";
    const rejectedEmail = "private-user@example.com";
    vi.stubGlobal(
      "fetch",
      vi.fn<typeof fetch>().mockResolvedValue(
        new Response(
          JSON.stringify({
            detail: [
              {
                type: "string_too_short",
                loc: ["body", "password"],
                msg: "String should have at least 8 characters",
                input: rejectedPassword,
              },
              {
                type: "value_error",
                loc: ["body", "email"],
                msg: "Invalid email address",
                ctx: { input: rejectedEmail },
              },
            ],
          }),
          { status: 422, headers: { "content-type": "application/json" } },
        ),
      ),
    );
    const request = new Request("http://frontend.test/api/auth/register", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ email: rejectedEmail, password: rejectedPassword }),
    });

    const response = await POST(request, { params: Promise.resolve({ authPath: ["register"] }) });
    const responseText = await response.text();

    expect(response.status).toBe(422);
    expect(responseText).not.toContain(rejectedPassword);
    expect(responseText).not.toContain(rejectedEmail);
    expect(JSON.parse(responseText)).toEqual({
      detail: [
        {
          type: "string_too_short",
          loc: ["body", "password"],
          msg: "String should have at least 8 characters",
        },
        {
          type: "value_error",
          loc: ["body", "email"],
          msg: "Invalid email address",
          ctx: {},
        },
      ],
    });
  });

  it("returns a controlled error when BACKEND_URL is missing", async () => {
    vi.stubEnv("BACKEND_URL", "");
    const fetchMock = vi.fn<typeof fetch>();
    vi.stubGlobal("fetch", fetchMock);
    const request = new Request("http://frontend.test/api/auth/login", { method: "POST", body: "{}" });

    const response = await POST(request, { params: Promise.resolve({ authPath: ["login"] }) });

    expect(response.status).toBe(503);
    expect(await response.json()).toEqual({ detail: "Authentication service is not configured." });
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it.each(["not a url", "file:///etc/passwd"])(
    "returns a controlled error when BACKEND_URL is invalid: %s",
    async (backendUrl) => {
      vi.stubEnv("BACKEND_URL", backendUrl);
      const fetchMock = vi.fn<typeof fetch>();
      vi.stubGlobal("fetch", fetchMock);
      const request = new Request("http://frontend.test/api/auth/login", { method: "POST", body: "{}" });

      const response = await POST(request, { params: Promise.resolve({ authPath: ["login"] }) });

      expect(response.status).toBe(500);
      expect(await response.json()).toEqual({
        detail: "Authentication service configuration is invalid.",
      });
      expect(fetchMock).not.toHaveBeenCalled();
    },
  );

  it("forwards refresh cookies and maps the refresh cookie path without changing security attributes", async () => {
    vi.stubEnv("BACKEND_URL", "http://backend.test:8000");
    const upstreamHeaders = new Headers({ "content-type": "application/json" });
    upstreamHeaders.append("set-cookie", "access_token=access; Path=/; HttpOnly; Secure; SameSite=lax");
    upstreamHeaders.append("set-cookie", "refresh_token=refresh; Path=/auth/refresh; HttpOnly; Secure; SameSite=lax");
    const fetchMock = vi.fn<typeof fetch>().mockResolvedValue(
      new Response(JSON.stringify({ status: "ok" }), { status: 200, headers: upstreamHeaders }),
    );
    vi.stubGlobal("fetch", fetchMock);

    const request = new Request("http://frontend.test/api/auth/refresh", {
      method: "POST",
      headers: { cookie: "refresh_token=refresh" },
    });
    const response = await POST(request, { params: Promise.resolve({ authPath: ["refresh"] }) });

    const [, init] = fetchMock.mock.calls[0] ?? [];
    expect(new Headers(init?.headers).get("cookie")).toBe("refresh_token=refresh");
    expect(response.headers.getSetCookie()).toEqual([
      "access_token=access; Path=/; HttpOnly; Secure; SameSite=lax",
      "refresh_token=refresh; Path=/api/auth/refresh; HttpOnly; Secure; SameSite=lax",
    ]);
  });

  it("maps logout cookie deletions to the browser-facing refresh path", async () => {
    vi.stubEnv("BACKEND_URL", "http://backend.test:8000");
    const upstreamHeaders = new Headers({ "content-type": "application/json" });
    upstreamHeaders.append("set-cookie", 'access_token=""; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=lax');
    upstreamHeaders.append(
      "set-cookie",
      'refresh_token=""; Path=/auth/refresh; Max-Age=0; HttpOnly; Secure; SameSite=lax',
    );
    vi.stubGlobal(
      "fetch",
      vi.fn<typeof fetch>().mockResolvedValue(
        new Response(JSON.stringify({ status: "ok" }), { status: 200, headers: upstreamHeaders }),
      ),
    );

    const request = new Request("http://frontend.test/api/auth/logout", { method: "POST" });
    const response = await POST(request, { params: Promise.resolve({ authPath: ["logout"] }) });

    expect(response.headers.getSetCookie()).toEqual([
      'access_token=""; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=lax',
      'refresh_token=""; Path=/api/auth/refresh; Max-Age=0; HttpOnly; Secure; SameSite=lax',
    ]);
  });

  it("returns an explicit error when the backend cannot be reached", async () => {
    vi.stubEnv("BACKEND_URL", "http://backend.test:8000");
    vi.stubGlobal("fetch", vi.fn<typeof fetch>().mockRejectedValue(new Error("network failure")));

    const request = new Request("http://frontend.test/api/auth/logout", { method: "POST" });
    const response = await POST(request, { params: Promise.resolve({ authPath: ["logout"] }) });

    expect(response.status).toBe(502);
    expect(await response.json()).toEqual({ detail: "Authentication service is unavailable." });
  });
});
