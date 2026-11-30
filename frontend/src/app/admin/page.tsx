"use client";

import { useCallback, useEffect, useState } from "react";
import { useAuth } from "@/components/AuthProvider";
import type {
  AIFailureItem,
  AIUsageSummary,
  CrawlJobItem,
  NewsSourceItem,
} from "@/lib/types";
import {
  adminCreateSource,
  adminGetAiUsage,
  adminListAiFailures,
  adminListCrawlJobs,
  adminListSources,
  adminTriggerCrawl,
  adminUpdateSource,
} from "@/services/api";

export default function AdminPage() {
  const { user, loading: authLoading } = useAuth();
  const [sources, setSources] = useState<NewsSourceItem[]>([]);
  const [jobs, setJobs] = useState<CrawlJobItem[]>([]);
  const [failures, setFailures] = useState<AIFailureItem[]>([]);
  const [aiUsage, setAiUsage] = useState<AIUsageSummary | null>(null);

  const [name, setName] = useState("");
  const [feedUrl, setFeedUrl] = useState("");
  const [sourceType, setSourceType] = useState<"rss" | "api">("rss");
  const [attribution, setAttribution] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    if (!user || user.role !== "admin") return;
    try {
      const [s, j, f, u] = await Promise.all([
        adminListSources(),
        adminListCrawlJobs(),
        adminListAiFailures(),
        adminGetAiUsage(),
      ]);
      setSources(s);
      setJobs(j);
      setFailures(f);
      setAiUsage(u);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to load admin telemetry.");
    }
  }, [user]);

  useEffect(() => {
    if (authLoading || !user || user.role !== "admin") return;
    let cancelled = false;
    Promise.all([
      adminListSources(),
      adminListCrawlJobs(),
      adminListAiFailures(),
      adminGetAiUsage(),
    ])
      .then(([s, j, f, u]) => {
        if (cancelled) return;
        setSources(s);
        setJobs(j);
        setFailures(f);
        setAiUsage(u);
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(
            err instanceof Error ? err.message : "Failed to load admin telemetry.",
          );
        }
      });
    return () => {
      cancelled = true;
    };
  }, [authLoading, user]);

  async function handleAddSource(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setMessage(null);
    try {
      await adminCreateSource({
        name,
        feed_url: feedUrl,
        source_type: sourceType,
        attribution_text: attribution || name,
        enabled: true,
      });
      setName("");
      setFeedUrl("");
      setAttribution("");
      setMessage("Permitted news source registered.");
      await loadAll();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to create source.");
    }
  }

  async function handleToggleSource(source: NewsSourceItem) {
    await adminUpdateSource(source.id, { enabled: !source.enabled });
    await loadAll();
  }

  async function handleCrawl(sourceId: string) {
    setError(null);
    setMessage(null);
    try {
      const job = await adminTriggerCrawl(sourceId);
      setMessage(
        `Crawl ${job.status}: inserted ${job.items_inserted}, skipped ${job.items_skipped_duplicate}.`,
      );
      await loadAll();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Crawl failed.");
    }
  }

  if (!authLoading && (!user || user.role !== "admin")) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-12 text-center sm:px-6">
        <div className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
          <h1 className="text-2xl font-bold text-slate-900">Administrator Console</h1>
          <p className="mt-2 text-sm text-slate-600">
            Administrator privileges are required to manage news sources and monitor workers.
          </p>
        </div>
      </div>
    );
  }

  return (
    <section className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <h1 className="text-2xl font-bold text-slate-900">
        Operations & Ingestion Console
      </h1>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800">
          {error}
        </div>
      )}
      {message && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800">
          {message}
        </div>
      )}

      {aiUsage && (
        <div className="grid gap-4 sm:grid-cols-4">
          <div className="rounded-xl border border-slate-200 bg-white p-4">
            <p className="text-xs text-slate-500">AI Versions Completed</p>
            <p className="mt-1 text-2xl font-bold">{aiUsage.total_versions_completed}</p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4">
            <p className="text-xs text-slate-500">AI Versions Failed</p>
            <p className="mt-1 text-2xl font-bold text-rose-700">
              {aiUsage.total_versions_failed}
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4">
            <p className="text-xs text-slate-500">Total Tokens</p>
            <p className="mt-1 text-2xl font-bold">{aiUsage.total_tokens}</p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4">
            <p className="text-xs text-slate-500">Estimated AI Cost</p>
            <p className="mt-1 text-2xl font-bold">
              ${aiUsage.total_estimated_cost_usd.toFixed(4)}
            </p>
          </div>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <form
          onSubmit={handleAddSource}
          className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
        >
          <h2 className="text-base font-bold text-slate-900">Add Permitted Source</h2>
          <div className="mt-4 space-y-3">
            <input
              type="text"
              required
              placeholder="Publisher name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              type="url"
              required
              placeholder="https://publisher.example/rss.xml"
              value={feedUrl}
              onChange={(e) => setFeedUrl(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <select
              value={sourceType}
              onChange={(e) => setSourceType(e.target.value as "rss" | "api")}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="rss">RSS / Atom</option>
              <option value="api">Licensed JSON API</option>
            </select>
            <input
              type="text"
              placeholder="Attribution text"
              value={attribution}
              onChange={(e) => setAttribution(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <button
              type="submit"
              className="w-full rounded-lg bg-sky-700 px-4 py-2 text-sm font-semibold text-white hover:bg-sky-800"
            >
              Register Source
            </button>
          </div>
        </form>

        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-2">
          <h2 className="text-base font-bold text-slate-900">
            Configured Sources ({sources.length})
          </h2>
          <div className="mt-4 space-y-3">
            {sources.map((src) => (
              <div
                key={src.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 p-3 text-sm"
              >
                <div className="min-w-0 flex-1">
                  <p className="font-semibold text-slate-900">
                    {src.name}{" "}
                    <span className="text-xs uppercase text-slate-500">
                      ({src.source_type})
                    </span>
                  </p>
                  <p className="truncate text-xs text-slate-500">{src.feed_url}</p>
                </div>
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() => void handleToggleSource(src)}
                    className="rounded-lg border border-slate-300 px-2.5 py-1 text-xs font-semibold"
                  >
                    {src.enabled ? "Disable" : "Enable"}
                  </button>
                  <button
                    type="button"
                    onClick={() => void handleCrawl(src.id)}
                    className="rounded-lg bg-slate-900 px-2.5 py-1 text-xs font-semibold text-white"
                  >
                    Run Crawl
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-base font-bold text-slate-900">Recent Crawl Jobs</h2>
          <div className="mt-3 space-y-2 text-xs">
            {jobs.length === 0 ? (
              <p className="text-slate-500">No crawl jobs recorded yet.</p>
            ) : (
              jobs.slice(0, 10).map((job) => (
                <div
                  key={job.id}
                  className="rounded-lg border border-slate-200 p-2.5"
                >
                  <span className="font-semibold uppercase">{job.status}</span> ·
                  fetched {job.items_fetched}, inserted {job.items_inserted}, skipped{" "}
                  {job.items_skipped_duplicate}
                  {job.error_message && (
                    <p className="mt-1 text-rose-700">{job.error_message}</p>
                  )}
                </div>
              ))
            )}
          </div>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="text-base font-bold text-slate-900">Recent AI Failures</h2>
          <div className="mt-3 space-y-2 text-xs">
            {failures.length === 0 ? (
              <p className="text-slate-500">No failed AI generations.</p>
            ) : (
              failures.slice(0, 10).map((fail) => (
                <div
                  key={fail.id}
                  className="rounded-lg border border-rose-200 bg-rose-50 p-2.5 text-rose-900"
                >
                  <span className="font-semibold">
                    {fail.cefr_level} ({fail.ai_model})
                  </span>
                  : {fail.error_message}
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
