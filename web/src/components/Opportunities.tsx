"use client";

import { useMemo, useState } from "react";
import type { Match } from "@/lib/types";
import { Icon, ScoreRing, SectionHeading, TypeBadge, daysLabel, fmtDate } from "./ui";

const DIMENSIONS: { key: string; label: string; max: number }[] = [
  { key: "field_fit", label: "Field fit", max: 35 },
  { key: "academic", label: "Academic strength", max: 20 },
  { key: "interest_boost", label: "Interests & experience", max: 15 },
  { key: "goal_fit", label: "Goal alignment", max: 10 },
  { key: "urgency", label: "Deadline urgency", max: 10 },
  { key: "competitiveness_fit", label: "Level match", max: 10 },
];

export function Opportunities({
  matches,
  selectedId,
  onSelect,
  onTrack,
  onEssay,
  onInterview,
  onDiscover,
  busy,
}: {
  matches: Match[];
  selectedId: string | null;
  onSelect: (id: string | null) => void;
  onTrack: (id: string) => void;
  onEssay: (id: string) => void;
  onInterview: (id: string) => void;
  onDiscover: () => void;
  busy: string | null;
}) {
  const [type, setType] = useState("all");
  const [q, setQ] = useState("");
  const [sort, setSort] = useState<"fit" | "deadline" | "effort">("fit");

  const types = useMemo(() => ["all", ...Array.from(new Set(matches.map((m) => m.type)))], [matches]);

  const filtered = useMemo(() => {
    const query = q.trim().toLowerCase();
    const list = matches.filter((m) => {
      if (type !== "all" && m.type !== type) return false;
      if (!query) return true;
      return `${m.title} ${m.org} ${m.tags.join(" ")} ${m.location}`.toLowerCase().includes(query);
    });
    return [...list].sort((a, b) => {
      if (sort === "deadline") return a.days_left - b.days_left;
      if (sort === "effort") return a.effort - b.effort || b.fit_score - a.fit_score;
      return b.fit_score - a.fit_score;
    });
  }, [matches, type, q, sort]);

  return (
    <div className="space-y-5">
      <SectionHeading
        eyebrow="Opportunity index"
        title="Matched to you, with the math shown"
        action={
          <button onClick={onDiscover} disabled={busy === "discover"} className="btn-primary !px-4 !py-2 text-xs">
            <Icon name="refresh" className={`h-3.5 w-3.5 ${busy === "discover" ? "animate-spin" : ""}`} />
            {busy === "discover" ? "Scoring…" : "Re-run discovery"}
          </button>
        }
      />
      <p className="-mt-2 max-w-2xl text-sm leading-relaxed text-ink-soft">
        Every match is scored out of 100 across eligibility, field fit, academics, goals and deadline — and every entry links to its official source.{" "}
        <span className="font-semibold text-ink">Seed data: confirm dates on the source page before applying.</span>
      </p>

      <div className="card flex flex-col gap-3 p-4 md:flex-row md:items-center">
        <div className="relative flex-1">
          <Icon name="search" className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-soft" />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search scholarships, orgs, tags…"
            className="input !pl-9"
          />
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          {types.map((t) => (
            <button
              key={t}
              onClick={() => setType(t)}
              className={`rounded-full px-3 py-1.5 text-xs font-semibold capitalize transition ${
                type === t ? "bg-ink text-cream" : "border border-line bg-cream text-ink-soft hover:text-ink"
              }`}
            >
              {t === "all" ? `All (${matches.length})` : t}
            </button>
          ))}
        </div>
        <select value={sort} onChange={(e) => setSort(e.target.value as "fit" | "deadline" | "effort")} className="input !w-auto !py-2 text-xs">
          <option value="fit">Sort: Best fit</option>
          <option value="deadline">Sort: Deadline soonest</option>
          <option value="effort">Sort: Easiest to apply</option>
        </select>
      </div>

      {filtered.length === 0 ? (
        <div className="card p-8 text-center">
          <p className="text-sm text-ink-soft">No matches with these filters. Try clearing the search or re-running discovery.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {filtered.map((m) => {
            const open = selectedId === m.opportunity_id;
            return (
              <div key={m.opportunity_id} className={`card overflow-hidden transition ${open ? "ring-2 ring-ink/10" : ""}`}>
                <button
                  onClick={() => onSelect(open ? null : m.opportunity_id)}
                  className="flex w-full items-start gap-4 p-4 text-left"
                >
                  <ScoreRing value={m.fit_score} size={56} />
                  <div className="min-w-0 flex-1">
                    <div className="mb-1.5 flex flex-wrap items-center gap-1.5">
                      <TypeBadge type={m.type} />
                      <span className={`chip ${m.days_left <= 21 ? "!border-accent/30 !bg-accent-soft !text-accent" : ""}`}>
                        <Icon name="clock" className="h-3 w-3" />
                        {daysLabel(m.days_left)} · {fmtDate(m.deadline)}
                      </span>
                      <span className="chip">
                        <Icon name="building" className="h-3 w-3" />
                        {m.location}
                      </span>
                      {m.verified ? <span className="chip-teal">Verified</span> : <span className="chip-gold">Seed · verify source</span>}
                    </div>
                    <h3 className="text-base font-bold leading-snug text-ink">{m.title}</h3>
                    <p className="text-sm text-ink-soft">{m.org}</p>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {m.tags.slice(0, 5).map((t) => (
                        <span key={t} className="chip !text-[10px] capitalize">
                          {t.replace(/_/g, " ")}
                        </span>
                      ))}
                    </div>
                  </div>
                  <div className="flex flex-col items-end gap-1">
                    <span className="text-[11px] font-semibold text-ink-soft">Effort {m.effort}/5</span>
                    <span className="text-[11px] font-semibold text-ink-soft">Selectivity {m.competitiveness}/5</span>
                    <span className="mt-2 inline-flex items-center gap-1 rounded-full border border-line px-2.5 py-1 text-[11px] font-semibold text-ink-soft">
                      {open ? "Hide" : "Why this match"} <Icon name="chevron" className={`h-3 w-3 transition ${open ? "rotate-90" : ""}`} />
                    </span>
                  </div>
                </button>

                {open && (
                  <div className="fade-up border-t border-line bg-paper/40 p-4 md:p-5">
                    <div className="grid gap-5 lg:grid-cols-[1.2fr_1fr]">
                      <div>
                        <div className="eyebrow mb-2">Why it matched</div>
                        <ul className="space-y-1.5">
                          {m.reasons.map((r, i) => (
                            <li key={i} className="flex gap-2 text-sm leading-relaxed text-ink-soft">
                              <span className="mt-[9px] h-1.5 w-1.5 shrink-0 rounded-full bg-teal" />
                              {r}
                            </li>
                          ))}
                        </ul>
                        <div className="mt-4 rounded-xl border border-line bg-cream p-3">
                          <div className="text-xs font-bold text-ink">Benefit</div>
                          <p className="mt-0.5 text-sm text-ink-soft">{m.benefits}</p>
                        </div>
                      </div>
                      <div>
                        <div className="eyebrow mb-2">Fit breakdown</div>
                        <div className="space-y-2">
                          {DIMENSIONS.map((d) => {
                            const val = m.dimensions[d.key] ?? 0;
                            return (
                              <div key={d.key} className="flex items-center gap-2">
                                <span className="w-36 shrink-0 text-xs text-ink-soft">{d.label}</span>
                                <div className="h-2 flex-1 overflow-hidden rounded-full bg-[#efe8da]">
                                  <div className="h-full rounded-full bg-ink" style={{ width: `${Math.min(100, (val / d.max) * 100)}%` }} />
                                </div>
                                <span className="w-10 text-right text-xs font-semibold text-ink">
                                  {val}/{d.max}
                                </span>
                              </div>
                            );
                          })}
                        </div>
                      </div>
                    </div>
                    <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-line pt-4">
                      <button onClick={() => onTrack(m.opportunity_id)} className="btn-primary !px-3.5 !py-2 text-xs">
                        <Icon name="check" className="h-3.5 w-3.5" /> Track application
                      </button>
                      <button onClick={() => onEssay(m.opportunity_id)} className="btn-accent !px-3.5 !py-2 text-xs">
                        <Icon name="pen" className="h-3.5 w-3.5" /> Draft essay
                      </button>
                      <button onClick={() => onInterview(m.opportunity_id)} className="btn-ghost !px-3.5 !py-2 text-xs">
                        <Icon name="mic" className="h-3.5 w-3.5" /> Mock interview
                      </button>
                      <a href={m.source_url} target="_blank" rel="noopener noreferrer" className="ml-auto inline-flex items-center gap-1 text-xs font-semibold text-ink-soft underline-offset-2 hover:text-ink hover:underline">
                        Verify on official source <Icon name="external" className="h-3.5 w-3.5" />
                      </a>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
