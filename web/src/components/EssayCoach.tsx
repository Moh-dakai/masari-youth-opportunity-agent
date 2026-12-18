"use client";

import { useMemo, useState } from "react";
import type { EssayResult, Match, Student } from "@/lib/types";
import { Icon, SectionHeading } from "./ui";

const RUBRIC_LABELS: Record<string, string> = {
  clarity: "Clarity",
  specificity: "Specificity",
  motivation: "Motivation",
  fit: "Programme fit",
  structure: "Structure",
};

export function EssayCoach({
  student,
  matches,
  initialOppId,
  initialResult,
  busy,
  onGenerate,
}: {
  student: Student;
  matches: Match[];
  initialOppId: string | null;
  initialResult: EssayResult | null;
  busy: string | null;
  onGenerate: (oppId: string, story: string) => Promise<EssayResult>;
}) {
  const [oppId, setOppId] = useState<string>(initialOppId || matches[0]?.opportunity_id || "");
  const [story, setStory] = useState<string>(student.story || "");
  const [result, setResult] = useState<EssayResult | null>(initialResult);
  const [copied, setCopied] = useState(false);

  const selected = useMemo(() => matches.find((m) => m.opportunity_id === oppId), [matches, oppId]);
  const loading = busy === "essay";

  async function generate() {
    if (!oppId) return;
    try {
      const res = await onGenerate(oppId, story);
      setResult(res);
    } catch {
      /* parent surfaces the error toast */
    }
  }

  async function copyDraft() {
    if (!result) return;
    try {
      await navigator.clipboard.writeText(result.draft);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  }

  return (
    <div className="space-y-5">
      <SectionHeading eyebrow="Essay coach" title="A strong first draft, from your story" />
      <p className="-mt-2 max-w-2xl text-sm leading-relaxed text-ink-soft">
        Masari turns your real experiences into a structured first draft and gives you a rubric-based review. It never invents awards — you stay the author and the
        coach helps you sharpen.
      </p>

      <div className="grid gap-5 lg:grid-cols-[0.9fr_1.5fr]">
        <div className="card h-fit p-4 md:p-5">
          <label className="label">Opportunity</label>
          <select value={oppId} onChange={(e) => setOppId(e.target.value)} className="input">
            {matches.map((m) => (
              <option key={m.opportunity_id} value={m.opportunity_id}>
                {m.title} — {m.org}
              </option>
            ))}
          </select>

          {selected && (
            <div className="mt-3 rounded-xl border border-line bg-paper/50 p-3">
              <div className="text-xs font-bold text-ink">{selected.org}</div>
              <p className="mt-1 text-xs leading-relaxed text-ink-soft">{selected.benefits}</p>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {selected.tags.slice(0, 4).map((t) => (
                  <span key={t} className="chip !text-[10px] capitalize">
                    {t.replace(/_/g, " ")}
                  </span>
                ))}
              </div>
            </div>
          )}

          <label className="label mt-4">Your story (the raw material)</label>
          <textarea
            value={story}
            onChange={(e) => setStory(e.target.value)}
            rows={9}
            className="input resize-y leading-relaxed"
            placeholder="Tell me about the moment that sparked your interest, what you've done about it, and what you want to change…"
          />
          <div className="mt-1 flex justify-between text-[11px] text-ink-soft">
            <span>{story.trim() ? `${story.trim().split(/\s+/).length} words` : "Tip: one real moment + one result"}</span>
            <span>{story.length} chars</span>
          </div>

          <button onClick={() => void generate()} disabled={loading || !oppId} className="btn-accent mt-4 w-full">
            <Icon name="pen" className="h-4 w-4" />
            {loading ? "Coaching your draft…" : result ? "Regenerate draft" : "Draft my essay"}
          </button>
          <p className="mt-2 text-center text-[11px] leading-relaxed text-ink-soft">
            {student.story ? "Your saved profile story is pre-filled — edit it freely." : "Add your story to get a personal draft."}
          </p>
        </div>

        <div className="space-y-4">
          {result ? (
            <>
              <div className="card p-5">
                <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="eyebrow mb-1">Draft for</div>
                    <h3 className="text-lg font-bold leading-snug text-ink">{result.opportunity_title}</h3>
                    <div className="mt-1.5 flex flex-wrap gap-1.5">
                      <span className="chip-accent">{result.feedback.word_count} words</span>
                      <span className="chip">{result.llm_used ? "LLM-enhanced" : "Deterministic draft"}</span>
                      <span className="chip">Ready to edit</span>
                    </div>
                  </div>
                  <button onClick={copyDraft} className="btn-ghost !px-3 !py-1.5 text-xs">
                    <Icon name="clipboard" className="h-3.5 w-3.5" />
                    {copied ? "Copied" : "Copy draft"}
                  </button>
                </div>
                <div className="rounded-2xl border border-line bg-paper/50 p-5 md:p-6">
                  <div className="space-y-3.5">
                    {result.draft.split(/\n\s*\n/).map((para, i) => (
                      <p key={i} className="text-[15px] leading-[1.75] text-ink">
                        {para}
                      </p>
                    ))}
                  </div>
                </div>
              </div>

              <div className="grid gap-4 md:grid-cols-2">
                <div className="card p-4 md:p-5">
                  <div className="eyebrow mb-3">Rubric feedback</div>
                  <div className="space-y-2.5">
                    {Object.entries(result.feedback.rubric).map(([key, val]) => (
                      <div key={key} className="flex items-center gap-2.5">
                        <span className="w-24 shrink-0 text-xs text-ink-soft">{RUBRIC_LABELS[key] ?? key}</span>
                        <div className="h-2 flex-1 overflow-hidden rounded-full bg-[#efe8da]">
                          <div className={`h-full rounded-full ${val >= 4 ? "bg-teal" : val >= 3 ? "bg-gold" : "bg-accent"}`} style={{ width: `${(val / 5) * 100}%` }} />
                        </div>
                        <span className="w-7 text-right text-xs font-bold text-ink">{val}/5</span>
                      </div>
                    ))}
                  </div>
                  <div className="mt-4 rounded-xl bg-paper/60 p-3">
                    <div className="text-[11px] font-bold uppercase tracking-wider text-teal">Outline blueprint</div>
                    <ol className="mt-1.5 space-y-1 text-xs leading-relaxed text-ink-soft">
                      {result.outline.map((o, i) => (
                        <li key={i} className="flex gap-1.5">
                          <span className="font-semibold text-ink">{i + 1}.</span>
                          {o}
                        </li>
                      ))}
                    </ol>
                  </div>
                </div>

                <div className="space-y-4">
                  <div className="card p-4 md:p-5">
                    <div className="eyebrow mb-2 text-teal">What works</div>
                    <ul className="space-y-2">
                      {result.feedback.strengths.map((s, i) => (
                        <li key={i} className="flex gap-2 text-xs leading-relaxed text-ink-soft">
                          <span className="mt-[6px] h-1.5 w-1.5 shrink-0 rounded-full bg-teal" />
                          {s}
                        </li>
                      ))}
                    </ul>
                  </div>
                  <div className="card p-4 md:p-5">
                    <div className="eyebrow mb-2 text-accent">Next edits</div>
                    <ul className="space-y-2">
                      {result.feedback.improvements.map((s, i) => (
                        <li key={i} className="flex gap-2 text-xs leading-relaxed text-ink-soft">
                          <span className="mt-[6px] h-1.5 w-1.5 shrink-0 rounded-full bg-accent" />
                          {s}
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              </div>
            </>
          ) : (
            <div className="card flex h-full min-h-[360px] flex-col items-center justify-center p-8 text-center">
              <div className="grid h-14 w-14 place-items-center rounded-2xl bg-accent-soft text-accent">
                <Icon name="pen" className="h-7 w-7" />
              </div>
              <h3 className="display mt-4 text-2xl">Your draft will appear here</h3>
              <p className="mt-1 max-w-sm text-sm leading-relaxed text-ink-soft">
                Pick an opportunity, add your story on the left and press <strong className="text-ink">Draft my essay</strong>. You&apos;ll get a full draft, an
                outline, and a 5-point rubric review.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
