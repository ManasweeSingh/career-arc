import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import LoginPage from "@/app/login/page";
import RegisterPage from "@/app/register/page";

const successfulResponse = () => ({ ok: true, status: 200, json: async () => ({ status: "ok" }) });

afterEach(() => {
  vi.restoreAllMocks();
  window.localStorage.clear();
  window.sessionStorage.clear();
});

describe("registration page", () => {
  it("renders accessible fields", () => {
    render(<RegisterPage />);

    expect(screen.getByRole("heading", { name: "Build a career with direction." })).toBeInTheDocument();
    expect(screen.getByLabelText("Email address")).toBeInTheDocument();
    expect(screen.getByLabelText("Password")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /continue/i })).toBeInTheDocument();
  });

  it("shows required, email, and password validation", async () => {
    const user = userEvent.setup();
    render(<RegisterPage />);
    const emailInput = screen.getByLabelText("Email address");

    await user.click(screen.getByRole("button", { name: /continue/i }));
    expect(screen.getByText("Enter your email address.")).toBeInTheDocument();
    expect(screen.getByText("Enter your password.")).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent("2 errors found");
    expect(emailInput).toHaveFocus();
    expect(emailInput).toHaveAttribute("aria-describedby", `${emailInput.id}-error`);

    await user.type(emailInput, "not-an-email");
    await user.type(screen.getByLabelText("Password"), "short");
    await user.click(screen.getByRole("button", { name: /continue/i }));
    expect(screen.getByText("Enter a valid email address.")).toBeInTheDocument();
    expect(screen.getByText("Use at least 8 characters.")).toBeInTheDocument();
  });

  it("focuses the password when it is the first invalid field", async () => {
    const user = userEvent.setup();
    render(<RegisterPage />);
    const passwordInput = screen.getByLabelText("Password");

    await user.type(screen.getByLabelText("Email address"), "user@example.com");
    await user.click(screen.getByRole("button", { name: /continue/i }));

    expect(screen.getByRole("status")).toHaveTextContent("1 error found");
    expect(passwordInput).toHaveFocus();
    expect(passwordInput).toHaveAttribute("aria-describedby", `${passwordInput.id}-error`);
    expect(screen.getByText("Enter your password.")).toBeInTheDocument();
  });

  it("submits valid data and renders duplicate-email errors", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn().mockResolvedValue({
      ok: false,
      status: 409,
      json: async () => ({ detail: "Email is already registered" }),
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<RegisterPage />);

    await user.type(screen.getByLabelText("Email address"), "user@example.com");
    await user.type(screen.getByLabelText("Password"), "correct horse");
    await user.click(screen.getByRole("button", { name: /continue/i }));

    await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("Email is already registered"));
    expect(fetchMock).toHaveBeenCalledWith("/api/auth/register", expect.objectContaining({
      credentials: "include",
      method: "POST",
      body: JSON.stringify({ email: "user@example.com", password: "correct horse" }),
    }));
  });

  it("shows loading and then a successful registration state", async () => {
    const user = userEvent.setup();
    let resolveRequest: (value: unknown) => void = () => undefined;
    const request = new Promise((resolve) => { resolveRequest = resolve; });
    vi.stubGlobal("fetch", vi.fn().mockReturnValue(request));
    render(<RegisterPage />);

    await user.type(screen.getByLabelText("Email address"), "user@example.com");
    await user.type(screen.getByLabelText("Password"), "correct horse");
    await user.click(screen.getByRole("button", { name: /continue/i }));
    expect(screen.getByRole("button", { name: /creating your space/i })).toBeDisabled();

    resolveRequest(successfulResponse());
    await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("Your account is ready"));
    expect(screen.getByRole("link", { name: "Continue to sign in" })).toHaveAttribute("href", "/login");
  });
});

describe("login page", () => {
  it("renders accessible fields", () => {
    render(<LoginPage />);

    expect(screen.getByRole("heading", { name: "Continue where you left off." })).toBeInTheDocument();
    expect(screen.getByLabelText("Email address")).toBeInTheDocument();
    expect(screen.getByLabelText("Password")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /continue/i })).toBeInTheDocument();
  });

  it("submits to login and renders generic API errors", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn().mockResolvedValue({
      ok: false,
      status: 401,
      json: async () => ({ detail: "Invalid credentials" }),
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<LoginPage />);

    await user.type(screen.getByLabelText("Email address"), "user@example.com");
    await user.type(screen.getByLabelText("Password"), "wrong password");
    await user.click(screen.getByRole("button", { name: /continue/i }));

    await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("Invalid credentials"));
    expect(fetchMock).toHaveBeenCalledWith("/api/auth/login", expect.objectContaining({ credentials: "include" }));
  });

  it("handles successful login without exposing tokens or storing auth state", async () => {
    const user = userEvent.setup();
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(successfulResponse()));
    render(<LoginPage />);

    await user.type(screen.getByLabelText("Email address"), "user@example.com");
    await user.type(screen.getByLabelText("Password"), "correct horse");
    await user.click(screen.getByRole("button", { name: /continue/i }));

    await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("You are signed in"));
    expect(screen.queryByText(/access_token|refresh_token|eyJ/i)).not.toBeInTheDocument();
    expect(window.localStorage.length).toBe(0);
    expect(window.sessionStorage.length).toBe(0);
  });
});