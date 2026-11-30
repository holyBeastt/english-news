import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { AuthProvider } from "@/components/AuthProvider";
import { ArticleReader } from "@/features/ArticleReader";

vi.mock("@/services/auth-storage", () => ({
  getStoredAccessToken: () => "mock-token",
  getStoredRefreshToken: () => null,
  getStoredUser: () => ({
    id: "u1",
    email: "learner@example.com",
    role: "learner",
    is_active: true,
    created_at: "2026-11-30T00:00:00Z",
    profile: {
      display_name: "Linh",
      cefr_level: "B1",
      daily_goal: 3,
      preferred_topics: [],
    },
  }),
  persistSession: vi.fn(),
  persistUser: vi.fn(),
  clearSession: vi.fn(),
}));

const submitArticleQuizMock = vi.fn().mockResolvedValue({
  article_version_id: "ver-1",
  score: 1,
  total_questions: 1,
  accuracy_percent: 100,
  results: [
    {
      quiz_id: "q-1",
      selected_option_index: 0,
      correct_option_index: 0,
      is_correct: true,
      explanation: "Solar energy is renewable.",
    },
  ],
});

vi.mock("@/services/api", () => ({
  fetchCurrentUser: vi.fn().mockResolvedValue({
    id: "u1",
    email: "learner@example.com",
    role: "learner",
    is_active: true,
    created_at: "2026-11-30T00:00:00Z",
    profile: {
      display_name: "Linh",
      cefr_level: "B1",
      daily_goal: 3,
      preferred_topics: [],
    },
  }),
  getArticleDetail: vi.fn().mockResolvedValue({
    id: "art-1",
    source_id: "src-1",
    source_name: "Science Wire",
    attribution_text: "Science Wire",
    title: "Solar Microgrids Power Rural Clinics",
    canonical_url: "https://example.org/solar-clinics",
    summary: "Clinics use solar batteries.",
    permitted_excerpt: "Rural clinics rely on solar microgrids.",
    author: "J. Lee",
    published_at: "2026-11-30T10:00:00Z",
    language: "en",
    estimated_cefr_level: "B1",
    cefr_disclaimer: "AI estimate only.",
    versions: [],
  }),
  getArticleVersion: vi.fn().mockResolvedValue({
    id: "ver-1",
    article_id: "art-1",
    cefr_level: "B1",
    adapted_title: "[B1] Solar Power Helps Clinics",
    short_summary: "Clinics stay powered with solar batteries.",
    adapted_content: "Rural health clinics now use solar panels and batteries.",
    generation_status: "completed",
    ai_provider: "mock",
    ai_model: "mock-cefr-v1",
    prompt_version: "v1.0.0",
    token_usage: 120,
    estimated_cost_usd: 0,
    generated_at: "2026-11-30T10:00:00Z",
    cefr_disclaimer: "AI-generated estimate.",
    vocabulary: [
      {
        id: "voc-1",
        word: "microgrid",
        lemma: "microgrid",
        part_of_speech: "noun",
        phonetic: "/ˈmaɪkroʊˌɡrɪd/",
        definition: "A small local power grid.",
        example: "The clinic installed a solar microgrid.",
      },
    ],
    quizzes: [
      {
        id: "q-1",
        question: "What powers the rural clinics?",
        question_type: "multiple_choice",
        order_index: 0,
        options: [
          { id: "o-1", option_index: 0, text: "Solar batteries" },
          { id: "o-2", option_index: 1, text: "Diesel trains" },
        ],
      },
    ],
  }),
  generateArticleVersion: vi.fn(),
  saveVocabularyWord: vi.fn(),
  submitArticleQuiz: (...args: unknown[]) => submitArticleQuizMock(...args),
}));

describe("ArticleReader", () => {
  it("loads adapted content, vocabulary, and grades submitted quiz", async () => {
    render(
      <AuthProvider>
        <ArticleReader articleId="art-1" />
      </AuthProvider>,
    );

    expect(
      await screen.findByText(/\[B1\] Solar Power Helps Clinics/i),
    ).toBeInTheDocument();
    expect(screen.getByText("microgrid")).toBeInTheDocument();

    fireEvent.click(screen.getByLabelText("Solar batteries"));
    fireEvent.click(screen.getByRole("button", { name: /Submit Quiz/i }));

    await waitFor(() =>
      expect(screen.getByText(/Score:/i)).toBeInTheDocument(),
    );
    expect(submitArticleQuizMock).toHaveBeenCalledTimes(1);
  });
});
