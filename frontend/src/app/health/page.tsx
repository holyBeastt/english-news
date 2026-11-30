"use client";

import { useEffect, useState } from "react";

interface HealthState {
  frontend: string;
  apiStatus: string;
}

export default function HealthPage() {
  const [state, setState] = useState<HealthState>({
    frontend: "ok",
    apiStatus: "checking...",
  });

  useEffect(() => {
    const baseUrl =
      process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";
    fetch(`${baseUrl}/api/v1/health`)
      .then((res) => (res.ok ? res.json() : Promise.reject(new Error("HTTP error"))))
      .then((data: { status?: string }) =>
        setState({ frontend: "ok", apiStatus: data.status ?? "unknown" }),
      )
      .catch(() =>
        setState({ frontend: "ok", apiStatus: "unreachable" }),
      );
  }, []);

  return (
    <main className="mx-auto max-w-2xl px-6 py-16">
      <h1 className="text-2xl font-bold text-slate-900">Platform Health</h1>
      <div className="mt-6 space-y-3 rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <p className="text-sm text-slate-700">
          Frontend status: <strong className="text-emerald-700">{state.frontend}</strong>
        </p>
        <p className="text-sm text-slate-700">
          Backend API status: <strong>{state.apiStatus}</strong>
        </p>
      </div>
    </main>
  );
}
