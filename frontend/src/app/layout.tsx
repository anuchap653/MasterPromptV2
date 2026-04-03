import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "The Prompt Architect",
  description: "Master Prompt Designer & AI Systems Architect",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="antialiased bg-slate-50 min-h-screen text-slate-900">
        {children}
      </body>
    </html>
  );
}
