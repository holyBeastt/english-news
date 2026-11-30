import type { Metadata } from "next";
import { AuthProvider } from "@/components/AuthProvider";
import { Navbar } from "@/components/Navbar";
import "./globals.css";

export const metadata: Metadata = {
  title: "English News Learning Platform",
  description:
    "Learn English through current permitted news adapted to CEFR levels A1-C2.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="flex min-h-screen flex-col bg-slate-50 text-slate-900 antialiased">
        <AuthProvider>
          <Navbar />
          <main className="flex-1">{children}</main>
          <footer className="border-t border-slate-200 bg-white py-5 text-center text-xs text-slate-500">
            AI-Powered English News Learning Platform · CEFR estimates are learning aids, not official certifications.
          </footer>
        </AuthProvider>
      </body>
    </html>
  );
}
