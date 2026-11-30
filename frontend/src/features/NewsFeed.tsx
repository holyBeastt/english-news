"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { CefrBadge } from "@/components/CefrBadge";
import { CEFR_LEVELS, type NewsArticleListItem } from "@/lib/types";
import { listNewsArticles } from "@/services/api";

export function NewsFeed() {
  const [articles, setArticles] = useState<NewsArticleListItem[]>([]);
  const [total, setTotal] = useState(0);
  const [level, setLevel] = useState<string>("");
  const [searchInput, setSearchInput] = useState("");
  const [activeQuery, setActiveQuery] = useState("");
  const [page, setPage] = useState(1);
  const [loadedKey, setLoadedKey] = useState<string>("");
  const [error, setError] = useState<string | null>(null);

  const queryKey = `${level}|${activeQuery}|${page}`;
  const loading = loadedKey !== queryKey;

  useEffect(() => {
    let cancelled = false;
    listNewsArticles({
      cefr_level: level || undefined,
      q: activeQuery || undefined,
      page,
      page_size: 12,
    })
      .then((res) => {
        if (!cancelled) {
          setArticles(res.items);
          setTotal(res.total);
          setError(null);
          setLoadedKey(queryKey);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(
            err instanceof Error ? err.message : "Could not load news articles.",
          );
          setLoadedKey(queryKey);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [level, activeQuery, page, queryKey]);

  const totalPages = Math.max(1, Math.ceil(total / 12));

  return (
    <section className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <div className="rounded-2xl bg-gradient-to-br from-sky-900 via-sky-800 to-slate-900 p-6 text-white shadow-sm sm:p-8">
        <span className="inline-flex rounded-full bg-white/15 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-sky-100">
          CEFR A1-C2 News Study
        </span>
        <h1 className="mt-3 text-3xl font-bold tracking-tight sm:text-4xl">
          Learn English Through Current News
        </h1>
        <p className="mt-2 max-w-2xl text-sm text-sky-100 sm:text-base">
          Browse articles from permitted news publishers, adapt stories to your
          CEFR level on demand, save key vocabulary, and check comprehension
          with quizzes.
        </p>
      </div>

      <div className="mt-6 flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:flex-row sm:items-center sm:justify-between">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            setPage(1);
            setActiveQuery(searchInput.trim());
          }}
          className="flex flex-1 gap-2"
        >
          <input
            type="search"
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            placeholder="Search headlines or summaries..."
            aria-label="Search news articles"
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-sky-600 focus:outline-none"
          />
          <button
            type="submit"
            className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-800"
          >
            Search
          </button>
        </form>

        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={() => {
              setLevel("");
              setPage(1);
            }}
            className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${
              level === ""
                ? "bg-sky-700 text-white"
                : "bg-slate-100 text-slate-700 hover:bg-slate-200"
            }`}
          >
            All
          </button>
          {CEFR_LEVELS.map((lvl) => (
            <button
              key={lvl}
              type="button"
              onClick={() => {
                setLevel(lvl);
                setPage(1);
              }}
              className={`rounded-lg px-2.5 py-1.5 text-xs font-semibold ${
                level === lvl
                  ? "bg-sky-700 text-white"
                  : "bg-slate-100 text-slate-700 hover:bg-slate-200"
              }`}
            >
              {lvl}
            </button>
          ))}
        </div>
      </div>

      {error && (
        <div
          role="alert"
          className="mt-6 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800"
        >
          {error}
        </div>
      )}

      {loading ? (
        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((idx) => (
            <div
              key={idx}
              className="h-52 animate-pulse rounded-xl border border-slate-200 bg-white p-5"
            />
          ))}
        </div>
      ) : articles.length === 0 ? (
        <div className="mt-6 rounded-xl border border-slate-200 bg-white p-8 text-center">
          <p className="text-base font-semibold text-slate-900">
            No articles match your current filter.
          </p>
          <p className="mt-1 text-sm text-slate-600">
            Configure a permitted RSS/API feed in Admin or clear the level/search filter.
          </p>
        </div>
      ) : (
        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {articles.map((article) => (
            <article
              key={article.id}
              className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-sky-300"
            >
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span className="truncate text-xs font-medium text-slate-500">
                    {article.attribution_text || article.source_name}
                  </span>
                  <CefrBadge level={article.estimated_cefr_level} />
                </div>
                <h2 className="mt-2 text-lg font-bold leading-snug text-slate-900">
                  <Link
                    href={`/articles/${article.id}`}
                    className="hover:text-sky-700"
                  >
                    {article.title}
                  </Link>
                </h2>
                <p className="mt-2 line-clamp-3 text-sm text-slate-600">
                  {article.summary || "Open article to read and adapt to your CEFR level."}
                </p>
              </div>

              <div className="mt-4 border-t border-slate-100 pt-3">
                {article.available_levels.length > 0 && (
                  <p className="mb-2 text-xs text-slate-500">
                    Cached adaptations:{" "}
                    <span className="font-semibold text-slate-700">
                      {article.available_levels.join(", ")}
                    </span>
                  </p>
                )}
                <div className="flex items-center justify-between gap-2 text-xs">
                  <Link
                    href={`/articles/${article.id}`}
                    className="rounded-lg bg-sky-700 px-3 py-1.5 font-semibold text-white hover:bg-sky-800"
                  >
                    Study Article
                  </Link>
                  <a
                    href={article.canonical_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="font-medium text-slate-600 underline hover:text-slate-900"
                  >
                    Original source
                  </a>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}

      {total > 12 && (
        <div className="mt-8 flex items-center justify-center gap-3 text-sm">
          <button
            type="button"
            disabled={page <= 1}
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            className="rounded-lg border border-slate-300 px-3 py-1.5 disabled:opacity-40"
          >
            Previous
          </button>
          <span className="text-slate-600">
            Page {page} of {totalPages}
          </span>
          <button
            type="button"
            disabled={page >= totalPages}
            onClick={() => setPage((p) => p + 1)}
            className="rounded-lg border border-slate-300 px-3 py-1.5 disabled:opacity-40"
          >
            Next
          </button>
        </div>
      )}
    </section>
  );
}
