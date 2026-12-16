export type ApiFieldErrors = Record<string, string>;

export class ApiRequestError extends Error {
  fieldErrors: ApiFieldErrors;

  constructor(message: string, fieldErrors: ApiFieldErrors = {}) {
    super(message);
    this.name = "ApiRequestError";
    this.fieldErrors = fieldErrors;
  }
}

type ValidationDetail = {
  loc?: Array<string | number>;
  msg?: string;
};

type ApiErrorBody = {
  detail?: string | ValidationDetail[];
};

function normalizeError(body: ApiErrorBody, status: number): ApiRequestError {
  if (Array.isArray(body.detail)) {
    const fieldErrors: ApiFieldErrors = {};
    for (const detail of body.detail) {
      const field = detail.loc?.find((part) => typeof part === "string" && part !== "body");
      if (field && detail.msg) {
        fieldErrors[String(field)] = detail.msg;
      }
    }
    return new ApiRequestError("Please check the highlighted fields.", fieldErrors);
  }

  if (typeof body.detail === "string") {
    return new ApiRequestError(body.detail);
  }

  return new ApiRequestError(`The request could not be completed (${status}).`);
}

export async function postAuth(path: string, payload: Record<string, string>): Promise<void> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify(payload),
    });
  } catch {
    throw new ApiRequestError("We could not reach the coach right now. Please try again.");
  }

  if (response.ok) {
    return;
  }

  let body: ApiErrorBody = {};
  try {
    body = (await response.json()) as ApiErrorBody;
  } catch {
    // Keep the normalized fallback when the server does not return JSON.
  }
  throw normalizeError(body, response.status);
}