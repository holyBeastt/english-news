"""Tests for news listing, version retrieval, vocabulary bookmarking, and quiz grading."""

from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.learning import ArticleVocabulary, Quiz, QuizOption, Vocabulary
from app.models.news import ArticleVersion, NewsArticle, NewsSource


def test_news_feed_quiz_grading_and_vocabulary_progress(
    client: TestClient,
    db_session: Session,
) -> None:
    source = NewsSource(
        name="Science Daily",
        feed_url="https://example.org/science.xml",
        source_type="rss",
        allowed_domains=["example.org"],
        attribution_text="Science Daily",
        enabled=True,
    )
    db_session.add(source)
    db_session.flush()

    article = NewsArticle(
        source_id=source.id,
        title="Renewable Energy Reaches Record Milestone",
        canonical_url="https://example.org/articles/renewable-milestone",
        summary="Solar and wind generation expanded rapidly this year.",
        permitted_excerpt="Clean electricity capacity grew across global grids.",
        author="A. Reporter",
        published_at=datetime.now(UTC),
        content_hash="abc123hash",
        estimated_cefr_level="B1",
        suitability_status="approved",
    )
    db_session.add(article)
    db_session.flush()

    version = ArticleVersion(
        article_id=article.id,
        cefr_level="B1",
        adapted_title="Clean Energy Sets a New Record",
        short_summary="Wind and solar power grew quickly.",
        adapted_content="Clean electricity from wind and sun grew strongly this year.",
        generation_status="completed",
        ai_provider="mock",
        ai_model="mock-cefr-v1",
        prompt_version="v1.0.0",
        token_usage=120,
        estimated_cost_usd=0.001,
        generated_at=datetime.now(UTC),
    )
    db_session.add(version)
    db_session.flush()

    vocab = Vocabulary(
        word="renewable",
        lemma="renewable",
        part_of_speech="adjective",
        phonetic="/rɪˈnjuːəbl/",
    )
    db_session.add(vocab)
    db_session.flush()

    db_session.add(
        ArticleVocabulary(
            article_version_id=version.id,
            vocabulary_id=vocab.id,
            definition="Able to be replaced naturally without running out.",
            example="Solar power is a renewable energy source.",
        )
    )

    quiz = Quiz(
        article_version_id=version.id,
        question="What grew strongly this year?",
        question_type="multiple_choice",
        explanation="The adapted text notes that wind and solar power grew strongly.",
        order_index=0,
    )
    db_session.add(quiz)
    db_session.flush()

    db_session.add_all(
        [
            QuizOption(quiz_id=quiz.id, option_index=0, text="Coal mining", is_correct=False),
            QuizOption(quiz_id=quiz.id, option_index=1, text="Clean electricity", is_correct=True),
        ]
    )
    db_session.commit()

    # Public news feed & detail
    feed_resp = client.get("/api/v1/news?cefr_level=B1")
    assert feed_resp.status_code == 200
    assert feed_resp.json()["total"] == 1
    assert feed_resp.json()["items"][0]["available_levels"] == ["B1"]

    version_resp = client.get(f"/api/v1/articles/{article.id}/versions/B1")
    assert version_resp.status_code == 200
    v_data = version_resp.json()
    assert len(v_data["vocabulary"]) == 1
    assert len(v_data["quizzes"]) == 1
    # Answer key is NOT leaked prior to submission
    assert "is_correct" not in v_data["quizzes"][0]["options"][0]

    # Register learner
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "student@example.com", "password": "StrongPassword123!"},
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # Bookmark vocabulary
    save_vocab = client.post(
        f"/api/v1/vocabulary/{vocab.id}/save",
        headers=headers,
        json={"status": "learning"},
    )
    assert save_vocab.status_code == 200
    assert save_vocab.json()["status"] == "learning"

    # Submit quiz
    quiz_resp = client.post(
        f"/api/v1/quizzes/{version.id}/submit",
        headers=headers,
        json={"answers": [{"quiz_id": str(quiz.id), "selected_option_index": 1}]},
    )
    assert quiz_resp.status_code == 200
    assert quiz_resp.json()["score"] == 1
    assert quiz_resp.json()["accuracy_percent"] == 100.0

    # Progress summary reflects completed article & saved vocab
    prog_resp = client.get("/api/v1/progress/me", headers=headers)
    assert prog_resp.status_code == 200
    prog = prog_resp.json()
    assert prog["articles_completed"] == 1
    assert prog["saved_vocabulary_count"] == 1
    assert prog["average_score_percent"] == 100.0
