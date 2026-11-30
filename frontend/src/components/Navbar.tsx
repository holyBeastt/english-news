"use client";

import Link from "next/link";
import { useState } from "react";
import { useAuth } from "@/components/AuthProvider";

export function Navbar() {
  const { user, logout } = useAuth();
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3 sm:px-6">
        <Link
          href="/"
          className="flex items-center gap-2 text-base font-bold tracking-tight text-slate-900"
        >
          <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-sky-700 text-xs font-extrabold text-white">
            EN
          </span>
          <span>English News</span>
        </Link>

        <button
          type="button"
          onClick={() => setMenuOpen((prev) => !prev)}
          aria-label="Toggle navigation menu"
          className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-700 md:hidden"
        >
          Menu
        </button>

        <nav className="hidden items-center gap-5 text-sm font-medium text-slate-700 md:flex">
          <Link href="/" className="hover:text-sky-700">
            News Feed
          </Link>
          <Link href="/vocabulary" className="hover:text-sky-700">
            Vocabulary
          </Link>
          <Link href="/progress" className="hover:text-sky-700">
            Progress
          </Link>
          {user?.role === "admin" && (
            <Link href="/admin" className="hover:text-sky-700">
              Admin
            </Link>
          )}
          <Link href="/health" className="text-slate-500 hover:text-sky-700">
            Health
          </Link>

          {user ? (
            <div className="flex items-center gap-3 border-l border-slate-200 pl-4">
              <span className="text-xs text-slate-600">
                {user.profile?.display_name || user.email}
                {user.profile?.cefr_level ? ` (${user.profile.cefr_level})` : ""}
              </span>
              <button
                type="button"
                onClick={logout}
                className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-800 hover:bg-slate-100"
              >
                Sign out
              </button>
            </div>
          ) : (
            <div className="flex items-center gap-2 border-l border-slate-200 pl-4">
              <Link
                href="/login"
                className="rounded-lg px-3 py-1.5 text-slate-700 hover:bg-slate-100"
              >
                Log in
              </Link>
              <Link
                href="/register"
                className="rounded-lg bg-sky-700 px-3.5 py-1.5 font-semibold text-white hover:bg-sky-800"
              >
                Get started
              </Link>
            </div>
          )}
        </nav>
      </div>

      {menuOpen && (
        <nav className="space-y-2 border-t border-slate-200 px-4 py-3 text-sm font-medium text-slate-700 md:hidden">
          <Link href="/" onClick={() => setMenuOpen(false)} className="block py-1">
            News Feed
          </Link>
          <Link href="/vocabulary" onClick={() => setMenuOpen(false)} className="block py-1">
            Vocabulary
          </Link>
          <Link href="/progress" onClick={() => setMenuOpen(false)} className="block py-1">
            Progress
          </Link>
          {user?.role === "admin" && (
            <Link href="/admin" onClick={() => setMenuOpen(false)} className="block py-1">
              Admin
            </Link>
          )}
          {user ? (
            <button
              type="button"
              onClick={() => {
                logout();
                setMenuOpen(false);
              }}
              className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-left text-xs font-semibold"
            >
              Sign out ({user.email})
            </button>
          ) : (
            <div className="flex gap-2 pt-2">
              <Link
                href="/login"
                onClick={() => setMenuOpen(false)}
                className="rounded-lg border border-slate-300 px-3 py-1.5"
              >
                Log in
              </Link>
              <Link
                href="/register"
                onClick={() => setMenuOpen(false)}
                className="rounded-lg bg-sky-700 px-3 py-1.5 text-white"
              >
                Register
              </Link>
            </div>
          )}
        </nav>
      )}
    </header>
  );
}
