import type { Metadata } from "next";

import "./globals.css";

export const metadata: Metadata = {
  title: "AI Career Coach",
  description: "A focused foundation for career intelligence and coaching.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
