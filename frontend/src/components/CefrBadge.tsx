import type { CEFRLevel } from "@/lib/types";

const LEVEL_STYLES: Record<CEFRLevel, string> = {
  A1: "bg-emerald-100 text-emerald-800 border-emerald-200",
  A2: "bg-teal-100 text-teal-800 border-teal-200",
  B1: "bg-sky-100 text-sky-800 border-sky-200",
  B2: "bg-indigo-100 text-indigo-800 border-indigo-200",
  C1: "bg-purple-100 text-purple-800 border-purple-200",
  C2: "bg-rose-100 text-rose-800 border-rose-200",
};

export function CefrBadge({ level }: { level: string | null | undefined }) {
  if (!level) {
    return (
      <span className="inline-flex items-center rounded-full border border-slate-200 bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-slate-700">
        Unrated
      </span>
    );
  }
  const style =
    LEVEL_STYLES[level as CEFRLevel] ??
    "bg-slate-100 text-slate-800 border-slate-200";
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${style}`}
    >
      CEFR {level}
    </span>
  );
}
