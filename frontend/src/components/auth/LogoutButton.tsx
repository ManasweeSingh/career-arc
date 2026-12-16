"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { ApiRequestError, postAuth } from "@/lib/api";

export function LogoutButton() {
  const router = useRouter();
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");

  async function handleLogout() {
    if (isSubmitting) return;

    setIsSubmitting(true);
    setErrorMessage("");
    try {
      await postAuth("/auth/logout", {});
      router.replace("/login");
      router.refresh();
    } catch (error) {
      setErrorMessage(
        error instanceof ApiRequestError
          ? error.message
          : "We could not sign you out. Please try again.",
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="flex flex-col items-end gap-2">
      {errorMessage && <p className="text-sm text-[#E8A58B]" role="alert">{errorMessage}</p>}
      <button
        className="rounded border border-[#D8E3EF]/60 bg-[#D8E3EF] px-4 py-2 text-sm font-medium text-[#172F50] transition hover:border-[#E8A58B] hover:bg-[#E8A58B] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#E8A58B] disabled:cursor-not-allowed disabled:opacity-60"
        type="button"
        onClick={handleLogout}
        disabled={isSubmitting}
      >
        {isSubmitting ? "Signing out…" : "Sign out"}
      </button>
    </div>
  );
}
