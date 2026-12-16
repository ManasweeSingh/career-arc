const authEndpoints = new Set(["login", "register", "refresh", "logout"]);

type RouteContext = {
  params: Promise<{ authPath: string[] }>;
};

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function removeInputValues(value: unknown): unknown {
  if (Array.isArray(value)) {
    return value.map(removeInputValues);
  }
  if (!isRecord(value)) {
    return value;
  }

  const sanitized: Record<string, unknown> = {};
  for (const [key, nestedValue] of Object.entries(value)) {
    if (key.toLowerCase() !== "input") {
      sanitized[key] = removeInputValues(nestedValue);
    }
  }
  return sanitized;
}

function sanitizeValidationBody(body: unknown): Record<string, unknown> {
  if (!isRecord(body) || !Array.isArray(body.detail)) {
    return {
      detail: [{ type: "value_error", loc: ["body"], msg: "Request validation failed." }],
    };
  }

  const sanitized: Record<string, unknown> = {};
  for (const [key, value] of Object.entries(body)) {
    if (key !== "detail" && key.toLowerCase() !== "input") {
      sanitized[key] = removeInputValues(value);
    }
  }
  sanitized.detail = body.detail.map((error) =>
    isRecord(error)
      ? removeInputValues(error)
      : { type: "value_error", loc: ["body"], msg: "Invalid input." },
  );
  return sanitized;
}

function resolveBackendUrl(value: string | undefined): URL | Response {
  if (!value?.trim()) {
    return Response.json({ detail: "Authentication service is not configured." }, { status: 503 });
  }

  let url: URL;
  try {
    url = new URL(value.trim());
  } catch {
    return Response.json({ detail: "Authentication service configuration is invalid." }, { status: 500 });
  }

  if (
    !["http:", "https:"].includes(url.protocol) ||
    !url.hostname ||
    url.username ||
    url.password ||
    url.pathname !== "/" ||
    url.search ||
    url.hash
  ) {
    return Response.json({ detail: "Authentication service configuration is invalid." }, { status: 500 });
  }

  return url;
}

function rewriteRefreshCookiePath(cookie: string): string {
  return cookie.replace(/;\s*Path=\/auth\/refresh(?=;|$)/i, "; Path=/api/auth/refresh");
}

export const dynamic = "force-dynamic";

export async function POST(request: Request, { params }: RouteContext): Promise<Response> {
  const { authPath } = await params;
  if (authPath.length !== 1 || !authEndpoints.has(authPath[0])) {
    return Response.json({ detail: "Not found" }, { status: 404 });
  }

  const backendUrl = resolveBackendUrl(process.env.BACKEND_URL);
  if (backendUrl instanceof Response) return backendUrl;

  const headers = new Headers({
    "content-type": request.headers.get("content-type") ?? "application/json",
  });
  const cookie = request.headers.get("cookie");
  if (cookie) headers.set("cookie", cookie);

  let upstreamResponse: Response;
  try {
    upstreamResponse = await fetch(new URL(`/auth/${authPath[0]}`, backendUrl), {
      method: "POST",
      headers,
      body: await request.text(),
      cache: "no-store",
    });
  } catch {
    return Response.json({ detail: "Authentication service is unavailable." }, { status: 502 });
  }

  const responseHeaders = new Headers();
  const contentType = upstreamResponse.headers.get("content-type");
  if (contentType) responseHeaders.set("content-type", contentType);
  for (const setCookie of upstreamResponse.headers.getSetCookie()) {
    responseHeaders.append("set-cookie", rewriteRefreshCookiePath(setCookie));
  }

  let responseBody: BodyInit | null = upstreamResponse.body;
  if (upstreamResponse.status === 422) {
    let validationBody: unknown;
    try {
      validationBody = await upstreamResponse.json();
    } catch {
      validationBody = null;
    }
    responseBody = JSON.stringify(sanitizeValidationBody(validationBody));
    responseHeaders.set("content-type", "application/json");
  }

  return new Response(responseBody, {
    status: upstreamResponse.status,
    headers: responseHeaders,
  });
}
