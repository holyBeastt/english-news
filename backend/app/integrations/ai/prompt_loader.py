"""Versioned prompt template loader."""

from pathlib import Path

from app.schemas.common import CEFRLevel

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"


def load_prompt(prompt_version: str) -> str:
    """Load a version-controlled prompt template by version tag."""
    safe_version = Path(prompt_version).name
    prompt_path = PROMPTS_DIR / f"{safe_version}.md"
    if not prompt_path.is_file():
        raise FileNotFoundError(f"Prompt template {safe_version!r} not found in {PROMPTS_DIR}")
    return prompt_path.read_text(encoding="utf-8")


def render_lesson_prompt(
    *,
    prompt_version: str,
    cefr_level: CEFRLevel,
    source_name: str,
    title: str,
    excerpt: str,
) -> str:
    """Render the versioned lesson prompt with article metadata (no user PII)."""
    template = load_prompt(prompt_version)
    return template.format(
        cefr_level=cefr_level.value,
        source_name=source_name.strip() or "News Publisher",
        title=title.strip(),
        excerpt=excerpt.strip() or title.strip(),
    )
