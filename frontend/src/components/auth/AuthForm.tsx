"use client";

import Link from "next/link";
import { FormEvent, useEffect, useId, useRef, useState } from "react";

import { ApiRequestError, postAuth } from "@/lib/api";

type AuthMode = "login" | "register";

type AuthFormProps = {
  mode: AuthMode;
};

type FormValues = {
  email: string;
  password: string;
};

function validate(values: FormValues, mode: AuthMode): Record<string, string> {
  const errors: Record<string, string> = {};
  const email = values.email.trim();

  if (!email) {
    errors.email = "Enter your email address.";
  } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    errors.email = "Enter a valid email address.";
  }

  if (!values.password) {
    errors.password = "Enter your password.";
  } else if (mode === "register" && values.password.length < 8) {
    errors.password = "Use at least 8 characters.";
  }

  return errors;
}

export function AuthForm({ mode }: AuthFormProps) {
  const isLogin = mode === "login";
  const emailId = useId();
  const passwordId = useId();
  const emailInputRef = useRef<HTMLInputElement>(null);
  const passwordInputRef = useRef<HTMLInputElement>(null);
  const [values, setValues] = useState<FormValues>({ email: "", password: "" });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState("");
  const [validationAnnouncement, setValidationAnnouncement] = useState("");
  const [fieldToFocus, setFieldToFocus] = useState<keyof FormValues | null>(null);
  const [statusMessage, setStatusMessage] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    if (!fieldToFocus) return;

    const input = fieldToFocus === "email" ? emailInputRef.current : passwordInputRef.current;
    input?.focus();
    setFieldToFocus(null);
  }, [fieldToFocus]);

  function updateValue(field: keyof FormValues, value: string) {
    setValues((current) => ({ ...current, [field]: value }));
    setErrors((current) => ({ ...current, [field]: "" }));
    setFormError("");
    setValidationAnnouncement("");
    setStatusMessage("");
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (isSubmitting) return;

    const validationErrors = validate(values, mode);
    setErrors(validationErrors);
    setFormError("");
    setStatusMessage("");
    const invalidFields = Object.keys(validationErrors);
    if (invalidFields.length > 0) {
      const firstInvalidField = validationErrors.email ? "email" : "password";
      setValidationAnnouncement(
        `${invalidFields.length} ${invalidFields.length === 1 ? "error" : "errors"} found. The first invalid field is focused.`,
      );
      setFieldToFocus(firstInvalidField);
      return;
    }
    setValidationAnnouncement("");
    setFieldToFocus(null);

    setIsSubmitting(true);
    try {
      await postAuth(isLogin ? "/auth/login" : "/auth/register", {
        email: values.email.trim(),
        password: values.password,
      });
      setStatusMessage(isLogin ? "You are signed in. Your next chapter is ready when you are." : "Your account is ready. Sign in to continue.");
      setValues({ email: "", password: "" });
    } catch (error) {
      if (error instanceof ApiRequestError) {
        setErrors(error.fieldErrors);
        setFormError(error.message);
      } else {
        setFormError("Something went wrong. Please try again.");
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  const title = isLogin ? "Continue where you left off." : "Build a career with direction.";
  const description = isLogin
    ? "Return to the work you are shaping, one considered step at a time."
    : "A private space to understand your strengths and choose your next move. ";

  return (
    <>
      <div className="auth-heading">
        <p className="eyebrow eyebrow-dark">{isLogin ? "Welcome back" : "Begin here"}</p>
        <h2 id="auth-title">{title}</h2>
        <p>{description}</p>
      </div>

      {statusMessage ? (
        <div className="form-success" role="status">
          <span className="success-icon" aria-hidden="true">✓</span>
          <div>
            <strong>{statusMessage}</strong>
            {!isLogin && <Link href="/login">Continue to sign in</Link>}
          </div>
        </div>
      ) : (
        <form className="auth-form" onSubmit={handleSubmit} noValidate>
          <p className="sr-only" role="status" aria-live="polite" aria-atomic="true">
            {validationAnnouncement}
          </p>
          {formError && <div className="form-alert" role="alert">{formError}</div>}

          <div className="field-group">
            <label htmlFor={emailId}>Email address</label>
            <input
              ref={emailInputRef}
              id={emailId}
              name="email"
              type="email"
              autoComplete="email"
              value={values.email}
              onChange={(event) => updateValue("email", event.target.value)}
              aria-invalid={Boolean(errors.email)}
              aria-describedby={errors.email ? `${emailId}-error` : undefined}
              disabled={isSubmitting}
            />
            {errors.email && <p className="field-error" id={`${emailId}-error`}>{errors.email}</p>}
          </div>

          <div className="field-group">
            <div className="field-label-row">
              <label htmlFor={passwordId}>Password</label>
              {!isLogin && <span className="field-hint">8+ characters</span>}
            </div>
            <input
              ref={passwordInputRef}
              id={passwordId}
              name="password"
              type="password"
              autoComplete={isLogin ? "current-password" : "new-password"}
              value={values.password}
              onChange={(event) => updateValue("password", event.target.value)}
              aria-invalid={Boolean(errors.password)}
              aria-describedby={errors.password ? `${passwordId}-error` : undefined}
              disabled={isSubmitting}
            />
            {errors.password && <p className="field-error" id={`${passwordId}-error`}>{errors.password}</p>}
          </div>

          <button className="submit-button" type="submit" disabled={isSubmitting}>
            {isSubmitting ? <><span className="spinner" aria-hidden="true" /> {isLogin ? "Signing in" : "Creating your space"}</> : <>Continue <span className="button-arrow" aria-hidden="true">→</span></>}
          </button>
        </form>
      )}

      <p className="auth-switch">
        {isLogin ? "New to career clarity?" : "Already have an account?"}{" "}
        <Link href={isLogin ? "/register" : "/login"}>{isLogin ? "Create an account" : "Sign in"}</Link>
      </p>
    </>
  );
}