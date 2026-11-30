import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "SYNTHIQ — Universal AI Synthetic Data Platform",
  description: "Domain-independent synthetic data engineering platform with 6-layer research-grade validation.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className="bg-[#0a0d14] text-slate-100 antialiased min-h-screen">
        {children}
      </body>
    </html>
  );
}
