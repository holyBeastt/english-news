import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { AuthProvider } from "@/components/AuthProvider";
import { CefrBadge } from "@/components/CefrBadge";
import { AiDisclaimerBanner } from "@/components/AiDisclaimerBanner";
import HomePage from "@/app/page";

vi.mock("@/services/api", () => ({
  fetchCurrentUser: vi.fn(),
  listNewsArticles: vi.fn().mockResolvedValue({
    items: [
      {
        id: "art-1",
        source_id: "src-1",
        source_name: "Example Science",
        attribution_text: "Example Science",
        title: "Clean Energy Storage Expands",
        canonical_url: "https://example.org/clean-energy",
        summary: "Grid batteries support renewable power.",
        author: "Reporter",
        published_at: "2026-11-30T10:00:00Z",
        estimated_cefr_level: "B1",
        available_levels: ["B1"],
      },
    ],
    total: 1,
    page: 1,
    page_size: 12,
  }),
}));

describe("Core frontend components", () => {
  it("renders news feed heading and ingested article card", async () => {
    render(
      <AuthProvider>
        <HomePage />
      </AuthProvider>,
    );
    expect(
      screen.getByRole("heading", { name: /Learn English Through Current News/i }),
    ).toBeInTheDocument();
    expect(
      await screen.findByText(/Clean Energy Storage Expands/i),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Original source/i })).toHaveAttribute(
      "href",
      "https://example.org/clean-energy",
    );
  });

  it("renders CEFR badge and AI disclaimer with original source link", () => {
    render(
      <>
        <CefrBadge level="B2" />
        <AiDisclaimerBanner
          canonicalUrl="https://example.org/story"
          sourceName="Example News"
        />
      </>,
    );
    expect(screen.getByText("CEFR B2")).toBeInTheDocument();
    expect(screen.getByText(/not official language certifications/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Read original source article/i })).toHaveAttribute(
      "href",
      "https://example.org/story",
    );
  });
});
