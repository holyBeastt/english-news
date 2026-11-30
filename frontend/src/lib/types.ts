export type CEFRLevel = "A1" | "A2" | "B1" | "B2" | "C1" | "C2";

export const CEFR_LEVELS: CEFRLevel[] = ["A1", "A2", "B1", "B2", "C1", "C2"];

export type VocabularyStatus = "saved" | "learning" | "mastered";

export interface UserProfile {
  display_name: string;
  cefr_level: CEFRLevel;
  daily_goal: number;
  preferred_topics: string[];
}

export interface User {
  id: string;
  email: string;
  role: string;
  is_active: boolean;
  created_at: string;
  profile: UserProfile | null;
}

export interface AuthTokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: User;
}

export interface NewsArticleListItem {
  id: string;
  source_id: string;
  source_name: string;
  attribution_text: string;
  title: string;
  canonical_url: string;
  summary: string;
  author: string;
  published_at: string | null;
  estimated_cefr_level: CEFRLevel | null;
  available_levels: string[];
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface ArticleVersionSummary {
  id: string;
  cefr_level: CEFRLevel;
  generation_status: string;
  ai_provider: string;
  ai_model: string;
  prompt_version: string;
  generated_at: string | null;
}

export interface NewsArticleDetail {
  id: string;
  source_id: string;
  source_name: string;
  attribution_text: string;
  title: string;
  canonical_url: string;
  summary: string;
  permitted_excerpt: string;
  author: string;
  published_at: string | null;
  language: string;
  estimated_cefr_level: CEFRLevel | null;
  cefr_disclaimer: string;
  versions: ArticleVersionSummary[];
}

export interface VocabularyItem {
  id: string;
  word: string;
  lemma: string;
  part_of_speech: string;
  phonetic: string;
  definition: string;
  example: string;
}

export interface QuizOptionPublic {
  id: string;
  option_index: number;
  text: string;
}

export interface QuizQuestionPublic {
  id: string;
  question: string;
  question_type: string;
  order_index: number;
  options: QuizOptionPublic[];
}

export interface ArticleVersionDetail {
  id: string;
  article_id: string;
  cefr_level: CEFRLevel;
  adapted_title: string;
  short_summary: string;
  adapted_content: string;
  generation_status: string;
  ai_provider: string;
  ai_model: string;
  prompt_version: string;
  token_usage: number;
  estimated_cost_usd: number;
  generated_at: string | null;
  cefr_disclaimer: string;
  vocabulary: VocabularyItem[];
  quizzes: QuizQuestionPublic[];
}

export interface UserVocabularyItem {
  vocabulary_id: string;
  word: string;
  lemma: string;
  part_of_speech: string;
  phonetic: string;
  status: VocabularyStatus;
  saved_at: string;
  updated_at: string;
}

export interface QuizResultFeedback {
  quiz_id: string;
  selected_option_index: number;
  correct_option_index: number;
  is_correct: boolean;
  explanation: string;
}

export interface QuizSubmitResponse {
  article_version_id: string;
  score: number;
  total_questions: number;
  accuracy_percent: number;
  results: QuizResultFeedback[];
}

export interface UserProgressEntry {
  article_version_id: string;
  article_id: string;
  article_title: string;
  cefr_level: string;
  score: number;
  total_questions: number;
  completed_at: string;
}

export interface UserProgressSummary {
  articles_completed: number;
  quizzes_taken: number;
  average_score_percent: number;
  saved_vocabulary_count: number;
  mastered_vocabulary_count: number;
  recent_progress: UserProgressEntry[];
}

export interface NewsSourceItem {
  id: string;
  name: string;
  feed_url: string;
  source_type: string;
  allowed_domains: string[];
  attribution_text: string;
  enabled: boolean;
  last_crawled_at: string | null;
  created_at: string;
}

export interface CrawlJobItem {
  id: string;
  source_id: string;
  status: string;
  items_fetched: number;
  items_inserted: number;
  items_skipped_duplicate: number;
  retry_count: number;
  error_message: string | null;
  started_at: string;
  finished_at: string | null;
}

export interface AIFailureItem {
  id: string;
  article_id: string;
  cefr_level: string;
  ai_provider: string;
  ai_model: string;
  prompt_version: string;
  generation_status: string;
  error_message: string | null;
  updated_at: string;
}

export interface AIUsageSummary {
  total_versions_completed: number;
  total_versions_failed: number;
  total_tokens: number;
  total_estimated_cost_usd: number;
}
