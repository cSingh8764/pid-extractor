import "@fontsource-variable/atkinson-hyperlegible-next";
import "./globals.css";
import type { ReactNode } from "react";

export const metadata = {
  title: "pid-extractor",
  description: "Reads the tags off a P&ID so you can check and fix them.",
};

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
