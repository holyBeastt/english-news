import { apiRequest } from "@/lib/api-client";
import type {
  AIFailureItem,
  AIUsageSummary,
  ArticleVersionDetail,
  AuthTokenResponse,
  CEFRLevel,
  CrawlJobItem,
  NewsArticleDetail,
  NewsArticleListItem,
  NewsSourceItem,
  PaginatedResponse,
  QuizSubmitResponse,
  User,
  UserProfile,
  UserProgressSummary,
  UserVocabularyItem,
  VocabularyStatus,
} from "@/lib/types";

export function registerAccount(payload: {
  email: string;
  password: string;
  display_name: string;
  cefr_level: CEFRLevel;
}): Promise<AuthTokenResponse> {
  return apiRequest<AuthTokenResponse>("/api/v1/auth/register", {
    method: "POST",
    body: payload,
  });
}

export function loginAccount(payload: {
  email: string;
  password: string;
}): Promise<AuthTokenResponse> {
  return apiRequest<AuthTokenResponse>("/api/v1/auth/login", {
    method: "POST",
    body: payload,
  });
}

export function fetchCurrentUser(): Promise<User> {
  return apiRequest<User>("/api/v1/auth/me", { auth: true });
}

export function updateProfile(payload: {
  display_name?: string;
  cefr_level?: CEFRLevel;
  daily_goal?: number;
  preferred_topics?: string[];
}): Promise<UserProfile> {
  return apiRequest<UserProfile>("/api/v1/users/me/profile", {
    method: "PATCH",
    body: payload,
    auth: true,
  });
}

export function listNewsArticles(params: {
  cefr_level?: string;
  q?: string;
  page?: number;
  page_size?: number;
}): Promise<PaginatedResponse<NewsArticleListItem>> {
  const search = new URLSearchParams();
  if (params.cefr_level) search.set("cefr_level", params.cefr_level);
  if (params.q) search.set("q", params.q);
  if (params.page) search.set("page", String(params.page));
  if (params.page_size) search.set("page_size", String(params.page_size));
  const qs = search.toString();
  return apiRequest<PaginatedResponse<NewsArticleListItem>>(
    `/api/v1/news${qs ? `?${qs}` : ""}`,
  );
}

export function getArticleDetail(articleId: string): Promise<NewsArticleDetail> {
  return apiRequest<NewsArticleDetail>(`/api/v1/articles/${articleId}`);
}

export function getArticleVersion(
  articleId: string,
  level: CEFRLevel,
): Promise<ArticleVersionDetail> {
  return apiRequest<ArticleVersionDetail>(
    `/api/v1/articles/${articleId}/versions/${level}`,
  );
}

export function generateArticleVersion(
  articleId: string,
  level: CEFRLevel,
  forceRegenerate = false,
): Promise<ArticleVersionDetail> {
  return apiRequest<ArticleVersionDetail>(
    `/api/v1/articles/${articleId}/generate`,
    {
      method: "POST",
      body: { cefr_level: level, force_regenerate: forceRegenerate },
      auth: true,
    },
  );
}

export function listSavedVocabulary(): Promise<UserVocabularyItem[]> {
  return apiRequest<UserVocabularyItem[]>("/api/v1/vocabulary", { auth: true });
}

export function saveVocabularyWord(
  vocabularyId: string,
  status: VocabularyStatus,
): Promise<UserVocabularyItem> {
  return apiRequest<UserVocabularyItem>(`/api/v1/vocabulary/${vocabularyId}/save`, {
    method: "POST",
    body: { status },
    auth: true,
  });
}

export function removeSavedVocabulary(vocabularyId: string): Promise<void> {
  return apiRequest<void>(`/api/v1/vocabulary/${vocabularyId}`, {
    method: "DELETE",
    auth: true,
  });
}

export function submitArticleQuiz(
  articleVersionId: string,
  answers: Array<{ quiz_id: string; selected_option_index: number }>,
): Promise<QuizSubmitResponse> {
  return apiRequest<QuizSubmitResponse>(
    `/api/v1/quizzes/${articleVersionId}/submit`,
    {
      method: "POST",
      body: { answers },
      auth: true,
    },
  );
}

export function getProgressSummary(): Promise<UserProgressSummary> {
  return apiRequest<UserProgressSummary>("/api/v1/progress/me", { auth: true });
}

export function adminListSources(): Promise<NewsSourceItem[]> {
  return apiRequest<NewsSourceItem[]>("/api/v1/admin/sources", { auth: true });
}

export function adminCreateSource(payload: {
  name: string;
  feed_url: string;
  source_type: "rss" | "api";
  attribution_text: string;
  enabled: boolean;
}): Promise<NewsSourceItem> {
  return apiRequest<NewsSourceItem>("/api/v1/admin/sources", {
    method: "POST",
    body: payload,
    auth: true,
  });
}

export function adminUpdateSource(
  sourceId: string,
  payload: { enabled?: boolean; name?: string },
): Promise<NewsSourceItem> {
  return apiRequest<NewsSourceItem>(`/api/v1/admin/sources/${sourceId}`, {
    method: "PATCH",
    body: payload,
    auth: true,
  });
}

export function adminTriggerCrawl(sourceId: string): Promise<CrawlJobItem> {
  return apiRequest<CrawlJobItem>(`/api/v1/admin/sources/${sourceId}/crawl`, {
    method: "POST",
    auth: true,
  });
}

export function adminListCrawlJobs(): Promise<CrawlJobItem[]> {
  return apiRequest<CrawlJobItem[]>("/api/v1/admin/crawl-jobs", { auth: true });
}

export function adminListAiFailures(): Promise<AIFailureItem[]> {
  return apiRequest<AIFailureItem[]>("/api/v1/admin/ai-failures", { auth: true });
}

export function adminGetAiUsage(): Promise<AIUsageSummary> {
  return apiRequest<AIUsageSummary>("/api/v1/admin/ai-usage", { auth: true });
}
