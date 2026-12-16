import { NextRequest } from "next/server";
import { describe, expect, it } from "vitest";

import { middleware } from "./middleware";

describe("dashboard authentication middleware", () => {
  it("redirects requests without an access cookie to login", () => {
    const response = middleware(new NextRequest("http://frontend.test/dashboard"));

    expect(response.status).toBe(307);
    expect(response.headers.get("location")).toBe("http://frontend.test/login");
  });

  it("allows navigation when an access cookie is present without validating it", () => {
    const request = new NextRequest("http://frontend.test/dashboard");
    request.cookies.set("access_token", "unvalidated-token");

    const response = middleware(request);

    expect(response.headers.get("x-middleware-next")).toBe("1");
  });
});
