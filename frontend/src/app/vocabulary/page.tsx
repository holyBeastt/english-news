"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useAuth } from "@/components/AuthProvider";
import type { UserVocabularyItem, VocabularyStatus } from "@/lib/types";
import {
  listSavedVocabulary,
  removeSavedVocabulary,
  saveVocabularyWord,
} from "@/services/api";

const STATUSES: VocabularyStatus[] = ["saved", "learning", "mastered"];

export default function VocabularyPage() {
  const { user, loading: authLoading } = useAuth();
  const [items, setItems] = useState<UserVocabularyItem[]>([]);
  const [filterStatus, setFilterStatus] = useState<string>("");
  const [loadedForUserId, setLoadedForUserId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loading = Boolean(user) && loadedForUserId !== user?.id;

  useEffect(() => {
    if (authLoading || !user) {
      return;
    }
    let cancelled = false;
    listSavedVocabulary()
      .then((res) => {
        if (!cancelled) {
          setItems(res);
          setLoadedForUserId(user.id);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Could not load vocabulary.");
          setLoadedForUserId(user.id);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [authLoading, user]);

  async function handleStatusChange(vocabularyId: string, status: VocabularyStatus) {
    try {
      const updated = await saveVocabularyWord(vocabularyId, status);
      setItems((prev) =>
        prev.map((item) =>
          item.vocabulary_id === vocabularyId ? updated : item,
        ),
      );
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not update status.");
    }
  }

  async function handleRemove(vocabularyId: string) {
    try {
      await removeSavedVocabulary(vocabularyId);
      setItems((prev) => prev.filter((item) => item.vocabulary_id !== vocabularyId));
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not remove word.");
    }
  }

  if (!authLoading && !user) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-12 text-center sm:px-6">
        <div className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
          <h1 className="text-2xl font-bold text-slate-900">Saved Vocabulary</h1>
          <p className="mt-2 text-sm text-slate-600">
            Sign in to view and review your bookmarked English words.
          </p>
          <Link
            href="/login"
            className="mt-4 inline-block rounded-lg bg-sky-700 px-4 py-2 text-sm font-semibold text-white"
          >
            Sign in
          </Link>
        </div>
      </div>
    );
  }

  const visibleItems = filterStatus
    ? items.filter((item) => item.status === filterStatus)
    : items;

  return (
    <section className="mx-auto max-w-5xl px-4 py-8 sm:px-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Saved Vocabulary</h1>
          <p className="text-sm text-slate-600">
            Track words from news articles across saved, learning, and mastered stages.
          </p>
        </div>
        <div className="flex gap-1.5">
          <button
            type="button"
            onClick={() => setFilterStatus("")}
            className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${
              filterStatus === ""
                ? "bg-sky-700 text-white"
                : "bg-slate-200 text-slate-700"
            }`}
          >
            All ({items.length})
          </button>
          {STATUSES.map((st) => (
            <button
              key={st}
              type="button"
              onClick={() => setFilterStatus(st)}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold capitalize ${
                filterStatus === st
                  ? "bg-sky-700 text-white"
                  : "bg-slate-200 text-slate-700"
              }`}
            >
              {st}
            </button>
          ))}
        </div>
      </div>

      {error && (
        <div className="mt-4 rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800">
          {error}
        </div>
      )}

      {loading ? (
        <p className="mt-6 text-sm text-slate-500">Loading vocabulary...</p>
      ) : visibleItems.length === 0 ? (
        <div className="mt-6 rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-600">
          No saved vocabulary yet. Open any article and click &ldquo;Save word&rdquo;.
        </div>
      ) : (
        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {visibleItems.map((entry) => (
            <div
              key={entry.vocabulary_id}
              className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h2 className="text-lg font-bold text-slate-900">{entry.word}</h2>
                    <p className="text-xs text-slate-500">
                      {entry.part_of_speech} {entry.phonetic}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => void handleRemove(entry.vocabulary_id)}
                    className="text-xs text-slate-400 hover:text-rose-700"
                  >
                    Remove
                  </button>
                </div>
              </div>
              <div className="mt-4 flex gap-1.5">
                {STATUSES.map((st) => (
                  <button
                    key={st}
                    type="button"
                    onClick={() => void handleStatusChange(entry.vocabulary_id, st)}
                    className={`flex-1 rounded-md px-2 py-1 text-xs font-semibold capitalize ${
                      entry.status === st
                        ? "bg-slate-900 text-white"
                        : "border border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100"
                    }`}
                  >
                    {st}
                  </button>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
