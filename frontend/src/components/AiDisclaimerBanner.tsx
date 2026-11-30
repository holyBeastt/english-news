export function AiDisclaimerBanner({
  disclaimer,
  canonicalUrl,
  sourceName,
}: {
  disclaimer?: string;
  canonicalUrl: string;
  sourceName: string;
}) {
  return (
    <aside
      aria-label="AI content and source attribution notice"
      className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-950"
    >
      <p className="font-semibold">AI Learning Adaptation & Source Attribution</p>
      <p className="mt-1 leading-relaxed text-amber-900">
        {disclaimer ??
          "CEFR levels and adapted learning passages are AI-assisted estimates for study guidance, not official language certifications."}
      </p>
      <p className="mt-2">
        Original publisher: <strong>{sourceName}</strong> —{" "}
        <a
          href={canonicalUrl}
          target="_blank"
          rel="noopener noreferrer"
          className="font-medium text-sky-800 underline hover:text-sky-900"
        >
          Read original source article
        </a>
      </p>
    </aside>
  );
}
