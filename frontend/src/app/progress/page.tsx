"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useAuth } from "@/components/AuthProvider";
import { CefrBadge } from "@/components/CefrBadge";
import {
  CEFR_LEVELS,
  type CEFRLevel,
  type UserProgressSummary,
} from "@/lib/types";
import { getProgressSummary, updateProfile } from "@/services/api";

export default function ProgressPage() {
  const { user, loading: authLoading, refreshUser } = useAuth();
  const [summary, setSummary] = useState<UserProgressSummary | null>(null);
  const [cefrOverride, setCefrOverride] = useState<CEFRLevel | null>(null);
  const [dailyGoalOverride, setDailyGoalOverride] = useState<number | null>(null);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const cefrLevel = cefrOverride ?? user?.profile?.cefr_level ?? "B1";
  const dailyGoal = dailyGoalOverride ?? user?.profile?.daily_goal ?? 3;

  useEffect(() => {
    if (!authLoading && user) {
      getProgressSummary()
        .then(setSummary)
        .catch((err: unknown) =>
          setError(err instanceof Error ? err.message : "Could not load progress."),
        );
    }
  }, [authLoading, user]);

  async function handleSavePreferences(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setMessage(null);
    setError(null);
    try {
      await updateProfile({ cefr_level: cefrLevel, daily_goal: dailyGoal });
      await refreshUser();
      setCefrOverride(null);
      setDailyGoalOverride(null);
      setMessage("Learning preferences updated.");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Update failed.");
    } finally {
      setSaving(false);
    }
  }

  if (!authLoading && !user) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-12 text-center sm:px-6">
        <div className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
          <h1 className="text-2xl font-bold text-slate-900">Learning Progress</h1>
          <p className="mt-2 text-sm text-slate-600">
            Sign in to view your completed readings, quiz scores, and study preferences.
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

  return (
    <section className="mx-auto max-w-5xl space-y-6 px-4 py-8 sm:px-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Learning Progress</h1>
        <p className="text-sm text-slate-600">
          Review quiz performance, vocabulary mastery, and your target CEFR level.
        </p>
      </div>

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

      {summary && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <p className="text-xs font-medium text-slate-500">Articles Completed</p>
            <p className="mt-1 text-3xl font-bold text-slate-900">
              {summary.articles_completed}
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <p className="text-xs font-medium text-slate-500">Average Quiz Score</p>
            <p className="mt-1 text-3xl font-bold text-sky-700">
              {summary.average_score_percent}%
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <p className="text-xs font-medium text-slate-500">Saved Vocabulary</p>
            <p className="mt-1 text-3xl font-bold text-slate-900">
              {summary.saved_vocabulary_count}
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <p className="text-xs font-medium text-slate-500">Mastered Words</p>
            <p className="mt-1 text-3xl font-bold text-emerald-700">
              {summary.mastered_vocabulary_count}
            </p>
          </div>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <form
          onSubmit={handleSavePreferences}
          className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
        >
          <h2 className="text-base font-bold text-slate-900">Study Preferences</h2>
          <div className="mt-4 space-y-4">
            <div>
              <label className="block text-sm font-medium text-slate-700" htmlFor="prefCefr">
                Target CEFR Level
              </label>
              <select
                id="prefCefr"
                value={cefrLevel}
                onChange={(e) => setCefrOverride(e.target.value as CEFRLevel)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                {CEFR_LEVELS.map((lvl) => (
                  <option key={lvl} value={lvl}>
                    {lvl}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700" htmlFor="dailyGoal">
                Daily articles goal
              </label>
              <input
                id="dailyGoal"
                type="number"
                min={1}
                max={50}
                value={dailyGoal}
                onChange={(e) => setDailyGoalOverride(Number(e.target.value))}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <button
              type="submit"
              disabled={saving}
              className="w-full rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
            >
              {saving ? "Saving..." : "Save Preferences"}
            </button>
          </div>
        </form>

        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm lg:col-span-2">
          <h2 className="text-base font-bold text-slate-900">Completed Readings & Quizzes</h2>
          {!summary || summary.recent_progress.length === 0 ? (
            <p className="mt-4 text-sm text-slate-600">
              Complete a quiz on any article to record your first progress entry.
            </p>
          ) : (
            <div className="mt-4 divide-y divide-slate-100">
              {summary.recent_progress.map((entry) => (
                <div
                  key={entry.article_version_id}
                  className="flex flex-wrap items-center justify-between gap-2 py-3 text-sm"
                >
                  <div>
                    <Link
                      href={`/articles/${entry.article_id}`}
                      className="font-semibold text-slate-900 hover:text-sky-700"
                    >
                      {entry.article_title}
                    </Link>
                    <div className="mt-1 flex items-center gap-2">
                      <CefrBadge level={entry.cefr_level} />
                      <span className="text-xs text-slate-500">
                        {new Date(entry.completed_at).toLocaleDateString()}
                      </span>
                    </div>
                  </div>
                  <span className="font-bold text-sky-700">
                    {entry.score} / {entry.total_questions}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
