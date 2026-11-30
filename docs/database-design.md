# Database Design

PostgreSQL is the primary source of truth. All tables use UUID primary keys, UTC timestamps (`DateTime(timezone=True)`), foreign keys, and schema migrations managed exclusively via **Alembic**.

## Core Tables

| Table | Purpose | Key Constraints / Notes |
|---|---|---|
| `users` | User accounts (`email`, `password_hash`, `role`, `is_active`) | Unique `email`; Argon2id password hash |
| `user_profiles` | Learning preferences (`user_id`, `cefr_level`, `daily_goal`, `preferred_topics`) | 1:1 FK to `users` |
| `news_sources` | Approved publishers (`name`, `feed_url`, `source_type`, `allowed_domains`, `enabled`) | Unique `feed_url` |
| `news_articles` | Canonical article metadata (`source_id`, `title`, `canonical_url`, `summary`, `published_at`, `content_hash`, `estimated_cefr_level`) | Unique `canonical_url`; indexed `content_hash` |
| `article_versions` | CEFR-adapted learning versions (`article_id`, `cefr_level`, `adapted_title`, `short_summary`, `adapted_content`, `generation_status`, `ai_provider`, `ai_model`, `prompt_version`, `token_usage`, `estimated_cost_usd`) | Unique `(article_id, cefr_level, ai_model, prompt_version)` |
| `vocabularies` | Canonical vocabulary dictionary entries (`word`, `lemma`, `part_of_speech`, `phonetic`) | Unique `(lemma, part_of_speech)` |
| `article_vocabularies` | Vocabulary linked to a specific `article_version` (`article_version_id`, `vocabulary_id`, `definition`, `example`) | Unique `(article_version_id, vocabulary_id)` |
| `quizzes` | Comprehension questions for an `article_version` (`article_version_id`, `question`, `question_type`, `explanation`) | Cascade delete from `article_version` |
| `quiz_options` | Multiple-choice options (`quiz_id`, `option_index`, `text`, `is_correct`) | Cascade delete from `quiz` |
| `user_vocabularies` | Bookmarked words & mastery status (`user_id`, `vocabulary_id`, `status`, `saved_at`) | Unique `(user_id, vocabulary_id)` |
| `user_progress` | Reading & quiz completion history (`user_id`, `article_version_id`, `score`, `total_questions`, `completed_at`) | Unique `(user_id, article_version_id)` |
| `crawl_jobs` | Crawl execution audit log (`source_id`, `status`, `items_fetched`, `items_inserted`, `error_message`, `started_at`, `finished_at`) | Indexed `(source_id, started_at)` |

## Data Rules

1. Never modify production tables outside Alembic migrations.
2. Deduplicate ingested items by normalized `canonical_url` first, then `content_hash`.
3. Keep `ai_model`, `prompt_version`, `token_usage`, `estimated_cost_usd`, and `generation_status` on `article_versions` for auditability and safe regeneration.
