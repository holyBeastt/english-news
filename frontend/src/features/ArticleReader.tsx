"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { AiDisclaimerBanner } from "@/components/AiDisclaimerBanner";
import { useAuth } from "@/components/AuthProvider";
import { CefrBadge } from "@/components/CefrBadge";
import { ApiError } from "@/lib/api-client";
import {
  CEFR_LEVELS,
  type ArticleVersionDetail,
  type CEFRLevel,
  type NewsArticleDetail,
  type QuizSubmitResponse,
  type VocabularyStatus,
} from "@/lib/types";
import {
  generateArticleVersion,
  getArticleDetail,
  getArticleVersion,
  saveVocabularyWord,
  submitArticleQuiz,
} from "@/services/api";

export function ArticleReader({ articleId }: { articleId: string }) {
  const { user } = useAuth();
  const [article, setArticle] = useState<NewsArticleDetail | null>(null);
  const [selectedLevel, setSelectedLevel] = useState<CEFRLevel>("B1");
  const [version, setVersion] = useState<ArticleVersionDetail | null>(null);
  const [loadedArticleId, setLoadedArticleId] = useState<string | null>(null);
  const [loadingVersion, setLoadingVersion] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [savedVocabIds, setSavedVocabIds] = useState<Record<string, VocabularyStatus>>({});
  const [selectedAnswers, setSelectedAnswers] = useState<Record<string, number>>({});
  const [quizResult, setQuizResult] = useState<QuizSubmitResponse | null>(null);
  const [actionMessage, setActionMessage] = useState<string | null>(null);

  const loadingArticle = loadedArticleId !== articleId;

  const loadCachedVersion = useCallback(
    async (level: CEFRLevel) => {
      setLoadingVersion(true);
      setQuizResult(null);
      setSelectedAnswers({});
      try {
        const data = await getArticleVersion(articleId, level);
        setVersion(data);
      } catch (err: unknown) {
        if (err instanceof ApiError && err.status === 404) {
          setVersion(null);
        } else {
          setError(
            err instanceof Error ? err.message : "Failed to load CEFR version.",
          );
        }
      } finally {
        setLoadingVersion(false);
      }
    },
    [articleId],
  );

  useEffect(() => {
    let cancelled = false;
    getArticleDetail(articleId)
      .then((detail) => {
        if (cancelled) return;
        setArticle(detail);
        setLoadedArticleId(articleId);
        const preferred =
          user?.profile?.cefr_level ??
          (detail.versions[0]?.cefr_level as CEFRLevel | undefined) ??
          detail.estimated_cefr_level ??
          "B1";
        setSelectedLevel(preferred);
        return getArticleVersion(articleId, preferred)
          .then((ver) => {
            if (!cancelled) setVersion(ver);
          })
          .catch((err: unknown) => {
            if (cancelled) return;
            if (err instanceof ApiError && err.status === 404) {
              setVersion(null);
            } else {
              setError(
                err instanceof Error ? err.message : "Failed to load CEFR version.",
              );
            }
          });
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setError(
            err instanceof Error ? err.message : "Could not load article details.",
          );
          setLoadedArticleId(articleId);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [articleId, user?.profile?.cefr_level]);

  async function handleSelectLevel(level: CEFRLevel) {
    setSelectedLevel(level);
    setActionMessage(null);
    await loadCachedVersion(level);
  }

  async function handleGenerate(force = false) {
    setGenerating(true);
    setError(null);
    setActionMessage(null);
    try {
      const generated = await generateArticleVersion(articleId, selectedLevel, force);
      setVersion(generated);
      setQuizResult(null);
      setSelectedAnswers({});
      setActionMessage(`Loaded ${selectedLevel} adaptation.`);
    } catch (err: unknown) {
      setError(
        err instanceof Error
          ? err.message
          : "Sign in to generate an on-demand CEFR adaptation.",
      );
    } finally {
      setGenerating(false);
    }
  }

  async function handleSaveVocab(vocabularyId: string, status: VocabularyStatus) {
    setActionMessage(null);
    try {
      const saved = await saveVocabularyWord(vocabularyId, status);
      setSavedVocabIds((prev) => ({ ...prev, [vocabularyId]: saved.status }));
      setActionMessage(`Saved "${saved.word}" (${saved.status}).`);
    } catch (err: unknown) {
      setError(
        err instanceof Error ? err.message : "Sign in to bookmark vocabulary.",
      );
    }
  }

  async function handleSubmitQuiz(e: React.FormEvent) {
    e.preventDefault();
    if (!version) return;
    setError(null);
    const answers = version.quizzes.map((q) => ({
      quiz_id: q.id,
      selected_option_index: selectedAnswers[q.id] ?? -1,
    }));
    if (answers.some((a) => a.selected_option_index < 0)) {
      setError("Please select an answer for every question before submitting.");
      return;
    }
    try {
      const result = await submitArticleQuiz(version.id, answers);
      setQuizResult(result);
    } catch (err: unknown) {
      setError(
        err instanceof Error ? err.message : "Sign in to submit quiz answers.",
      );
    }
  }

  if (loadingArticle) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6">
        <div className="h-48 animate-pulse rounded-xl border border-slate-200 bg-white" />
      </div>
    );
  }

  if (!article) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6">
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-6 text-rose-800">
          {error ?? "Article not found."}
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6 px-4 py-8 sm:px-6">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            {article.attribution_text || article.source_name}
            {article.author ? ` · ${article.author}` : ""}
          </span>
          <CefrBadge level={article.estimated_cefr_level} />
        </div>
        <h1 className="mt-2 text-2xl font-bold text-slate-900 sm:text-3xl">
          {article.title}
        </h1>
        <p className="mt-3 text-sm leading-relaxed text-slate-700">
          {article.permitted_excerpt || article.summary}
        </p>
        <div className="mt-4">
          <a
            href={article.canonical_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center text-sm font-semibold text-sky-700 underline hover:text-sky-900"
          >
            View original article at {article.source_name}
          </a>
        </div>
      </div>

      <AiDisclaimerBanner
        disclaimer={version?.cefr_disclaimer ?? article.cefr_disclaimer}
        canonicalUrl={article.canonical_url}
        sourceName={article.source_name}
      />

      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-lg font-bold text-slate-900">
              Select CEFR Learning Level
            </h2>
            <p className="text-xs text-slate-500">
              Versions are generated on demand and cached to control AI cost.
            </p>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {CEFR_LEVELS.map((lvl) => (
              <button
                key={lvl}
                type="button"
                onClick={() => void handleSelectLevel(lvl)}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${
                  selectedLevel === lvl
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
            className="mt-4 rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800"
          >
            {error}
          </div>
        )}
        {actionMessage && (
          <div className="mt-4 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800">
            {actionMessage}
          </div>
        )}

        {loadingVersion ? (
          <p className="mt-6 text-sm text-slate-500">
            Loading {selectedLevel} adaptation...
          </p>
        ) : !version ? (
          <div className="mt-6 rounded-xl border border-dashed border-slate-300 bg-slate-50 p-6 text-center">
            <p className="text-sm text-slate-700">
              No cached <strong>{selectedLevel}</strong> adaptation exists yet.
            </p>
            {user ? (
              <button
                type="button"
                disabled={generating}
                onClick={() => void handleGenerate(false)}
                className="mt-3 rounded-lg bg-sky-700 px-4 py-2 text-sm font-semibold text-white hover:bg-sky-800 disabled:opacity-50"
              >
                {generating
                  ? `Generating ${selectedLevel} version...`
                  : `Generate ${selectedLevel} Adaptation`}
              </button>
            ) : (
              <p className="mt-3 text-sm text-slate-600">
                <Link href="/login" className="font-semibold text-sky-700 underline">
                  Sign in
                </Link>{" "}
                to generate a new CEFR adaptation on demand.
              </p>
            )}
          </div>
        ) : (
          <div className="mt-6 space-y-6">
            <div>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-xl font-bold text-slate-900">
                  {version.adapted_title}
                </h3>
                <span className="text-xs text-slate-500">
                  {version.ai_model} · {version.prompt_version}
                </span>
              </div>
              <p className="mt-2 rounded-lg bg-sky-50 p-3 text-sm font-medium text-sky-950">
                {version.short_summary}
              </p>
              <div className="mt-4 space-y-3 whitespace-pre-line text-base leading-relaxed text-slate-800">
                {version.adapted_content}
              </div>
            </div>

            <div>
              <h4 className="text-base font-bold text-slate-900">
                Key Vocabulary ({version.vocabulary.length})
              </h4>
              <div className="mt-3 grid gap-3 sm:grid-cols-2">
                {version.vocabulary.map((vocab) => {
                  const savedStatus = savedVocabIds[vocab.id];
                  return (
                    <div
                      key={vocab.id}
                      className="rounded-xl border border-slate-200 bg-slate-50 p-4"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <span className="text-base font-bold text-slate-900">
                            {vocab.word}
                          </span>{" "}
                          <span className="text-xs text-slate-500">
                            ({vocab.part_of_speech}) {vocab.phonetic}
                          </span>
                        </div>
                        {user && (
                          <button
                            type="button"
                            onClick={() =>
                              void handleSaveVocab(vocab.id, savedStatus ?? "saved")
                            }
                            className={`rounded-md px-2.5 py-1 text-xs font-semibold ${
                              savedStatus
                                ? "bg-emerald-700 text-white"
                                : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-100"
                            }`}
                          >
                            {savedStatus ? `Saved (${savedStatus})` : "Save word"}
                          </button>
                        )}
                      </div>
                      <p className="mt-2 text-sm text-slate-700">{vocab.definition}</p>
                      {vocab.example && (
                        <p className="mt-1 text-xs italic text-slate-600">
                          &ldquo;{vocab.example}&rdquo;
                        </p>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>

            <div>
              <h4 className="text-base font-bold text-slate-900">
                Reading Comprehension Quiz
              </h4>
              {!user && (
                <p className="mt-1 text-xs text-slate-600">
                  <Link href="/login" className="font-semibold text-sky-700 underline">
                    Log in
                  </Link>{" "}
                  to submit quiz answers and save your score.
                </p>
              )}
              <form onSubmit={handleSubmitQuiz} className="mt-3 space-y-4">
                {version.quizzes.map((quiz, qIdx) => {
                  const feedback = quizResult?.results.find(
                    (item) => item.quiz_id === quiz.id,
                  );
                  return (
                    <fieldset
                      key={quiz.id}
                      className="rounded-xl border border-slate-200 p-4"
                    >
                      <legend className="px-1 text-sm font-semibold text-slate-900">
                        {qIdx + 1}. {quiz.question}
                      </legend>
                      <div className="mt-2 space-y-2">
                        {quiz.options.map((opt) => (
                          <label
                            key={opt.id}
                            className="flex cursor-pointer items-center gap-2 text-sm text-slate-700"
                          >
                            <input
                              type="radio"
                              name={`quiz-${quiz.id}`}
                              value={opt.option_index}
                              checked={selectedAnswers[quiz.id] === opt.option_index}
                              onChange={() =>
                                setSelectedAnswers((prev) => ({
                                  ...prev,
                                  [quiz.id]: opt.option_index,
                                }))
                              }
                            />
                            <span>{opt.text}</span>
                          </label>
                        ))}
                      </div>
                      {feedback && (
                        <p
                          className={`mt-3 rounded-lg p-2.5 text-xs ${
                            feedback.is_correct
                              ? "bg-emerald-50 text-emerald-800"
                              : "bg-rose-50 text-rose-800"
                          }`}
                        >
                          <strong>
                            {feedback.is_correct ? "Correct!" : "Incorrect."}
                          </strong>{" "}
                          {feedback.explanation}
                        </p>
                      )}
                    </fieldset>
                  );
                })}

                {user && version.quizzes.length > 0 && (
                  <button
                    type="submit"
                    className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-800"
                  >
                    Submit Quiz
                  </button>
                )}
              </form>

              {quizResult && (
                <div className="mt-4 rounded-xl border border-sky-200 bg-sky-50 p-4 text-sm text-sky-950">
                  Score:{" "}
                  <strong>
                    {quizResult.score} / {quizResult.total_questions}
                  </strong>{" "}
                  ({quizResult.accuracy_percent}%) — Progress saved!
                </div>
              )}
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
