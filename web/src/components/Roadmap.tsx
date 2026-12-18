"use client";

import { useMemo } from "react";
import type { Reminder, Roadmap as RoadmapType, RoadmapTask } from "@/lib/types";
import { Icon, SectionHeading, fmtDate } from "./ui";

const CATEGORY_STYLES: Record<string, string> = {
  research: "bg-[#e8ecfa] text-[#33448a]",
  documents: "bg-gold-soft text-[#7a5814]",
  essay: "bg-accent-soft text-accent",
  references: "bg-[#efe7f8] text-[#6b3fa0]",
  skills: "bg-[#e9f2df] text-[#44702a]",
  submit: "bg-teal text-white",
  interview: "bg-teal-soft text-teal",
  exam: "bg-[#eee9dd] text-ink-soft",
};

function TaskItem({ task, onToggle }: { task: RoadmapTask; onToggle: () => void }) {
  return (
    <div className={`flex items-start gap-3 rounded-xl border p-3.5 transition ${task.done ? "border-line bg-paper/40" : "border-line bg-cream"}`}>
      <button
        onClick={onToggle}
        aria-label={task.done ? "Mark as not done" : "Mark as done"}
        className={`mt-0.5 grid h-5 w-5 shrink-0 place-items-center rounded-md border transition ${
          task.done ? "border-teal bg-teal text-white" : "border-[#cfc5b1] bg-cream hover:border-ink"
        }`}
      >
        {task.done && (
          <svg viewBox="0 0 24 24" className="h-3.5 w-3.5" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
            <path d="m5 12 4.5 4.5L19 7" />
          </svg>
        )}
      </button>
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <span className={`rounded-full px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide ${CATEGORY_STYLES[task.category] ?? "bg-[#eee9dd] text-ink-soft"}`}>
            {task.category}
          </span>
          <span className="inline-flex items-center gap-1 text-[11px] text-ink-soft">
            <Icon name="calendar" className="h-3 w-3" />
            {fmtDate(task.due_date)}
          </span>
          {task.opportunity_title && <span className="truncate text-[11px] font-medium text-ink-soft">· {task.opportunity_title}</span>}
        </div>
        <div className={`mt-1 text-sm font-semibold leading-snug ${task.done ? "text-ink-soft line-through" : "text-ink"}`}>{task.title}</div>
        <p className="mt-1 text-xs leading-relaxed text-ink-soft">{task.detail}</p>
      </div>
    </div>
  );
}

export function Roadmap({
  roadmap,
  reminders,
  busy,
  onBuild,
  onToggle,
  onReminderDone,
  onGoEssay,
}: {
  roadmap: RoadmapType | null;
  reminders: Reminder[];
  busy: string | null;
  onBuild: () => void;
  onToggle: (taskId: string) => void;
  onReminderDone: (reminderId: string) => void;
  onGoEssay: () => void;
}) {
  const weeks = useMemo(() => {
    if (!roadmap) return [];
    const map = new Map<number, RoadmapTask[]>();
    for (const t of roadmap.tasks) {
      const list = map.get(t.week) ?? [];
      list.push(t);
      map.set(t.week, list);
    }
    return Array.from(map.entries()).sort((a, b) => a[0] - b[0]);
  }, [roadmap]);

  const total = roadmap?.tasks.length ?? 0;
  const done = roadmap?.tasks.filter((t) => t.done).length ?? 0;
  const pct = total ? Math.round((done / total) * 100) : 0;

  return (
    <div className="space-y-5">
      <SectionHeading
        eyebrow="Your plan"
        title="From today to submitted"
        action={
          <button onClick={onBuild} disabled={busy === "roadmap"} className="btn-primary !px-4 !py-2 text-xs">
            <Icon name="refresh" className={`h-3.5 w-3.5 ${busy === "roadmap" ? "animate-spin" : ""}`} />
            {busy === "roadmap" ? "Building…" : roadmap ? "Rebuild roadmap" : "Build my roadmap"}
          </button>
        }
      />

      {!roadmap ? (
        <div className="card p-8 text-center">
          <div className="mx-auto grid h-12 w-12 place-items-center rounded-2xl bg-paper text-ink-soft">
            <Icon name="map" className="h-6 w-6" />
          </div>
          <h3 className="display mt-3 text-2xl">No roadmap yet</h3>
          <p className="mx-auto mt-1 max-w-md text-sm leading-relaxed text-ink-soft">
            I&apos;ll take your top eligible matches and turn them into a week-by-week plan: documents, references, essay drafts, submission dates and interview practice.
          </p>
          <button onClick={onBuild} disabled={busy === "roadmap"} className="btn-accent mt-4">
            <Icon name="map" className="h-4 w-4" />
            {busy === "roadmap" ? "Building your plan…" : "Build my roadmap"}
          </button>
        </div>
      ) : (
        <>
          <div className="card overflow-hidden">
            <div className="bg-navy p-5 text-cream md:p-6">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="text-[11px] font-semibold uppercase tracking-[0.16em] text-gold-soft">Goal</div>
                  <p className="mt-1 max-w-2xl text-sm leading-relaxed text-cream/85">{roadmap.summary}</p>
                </div>
                <div className="rounded-2xl border border-white/15 bg-white/5 px-4 py-3 text-center">
                  <div className="display text-3xl">{pct}%</div>
                  <div className="text-[11px] text-cream/65">
                    {done} of {total} tasks
                  </div>
                </div>
              </div>
              <div className="mt-4 h-2 overflow-hidden rounded-full bg-white/15">
                <div className="h-full rounded-full bg-gold transition-all" style={{ width: `${pct}%` }} />
              </div>
              <div className="mt-3 flex flex-wrap gap-2">
                {roadmap.target_opportunities.map((id) => (
                  <span key={id} className="rounded-full border border-white/15 bg-white/5 px-2.5 py-1 text-[11px] text-cream/80">
                    {id.replace(/-/g, " ")}
                  </span>
                ))}
              </div>
            </div>
          </div>

          <div className="grid gap-6 xl:grid-cols-[1.7fr_1fr]">
            <div className="space-y-6">
              {weeks.map(([week, tasks]) => (
                <div key={week}>
                  <div className="mb-2.5 flex items-center gap-3">
                    <span className="grid h-8 w-8 place-items-center rounded-full bg-ink text-xs font-bold text-cream">W{week}</span>
                    <div>
                      <div className="text-sm font-bold text-ink">{week === 0 ? "This week" : week === 1 ? "Next week" : `In ${week} weeks`}</div>
                      <div className="text-[11px] text-ink-soft">{tasks.filter((t) => t.done).length}/{tasks.length} done</div>
                    </div>
                    <div className="h-px flex-1 bg-line" />
                  </div>
                  <div className="space-y-2.5">
                    {tasks.map((t) => (
                      <TaskItem key={t.id} task={t} onToggle={() => onToggle(t.id)} />
                    ))}
                  </div>
                </div>
              ))}
            </div>

            <div className="space-y-5">
              <div className="card p-4">
                <div className="mb-3 flex items-center justify-between">
                  <div>
                    <div className="eyebrow">Nudges</div>
                    <div className="text-sm font-bold">Upcoming reminders</div>
                  </div>
                  <span className="chip-teal">{reminders.length} active</span>
                </div>
                {reminders.length === 0 ? (
                  <p className="text-sm text-ink-soft">No active reminders. Rebuild the roadmap to refresh them.</p>
                ) : (
                  <div className="space-y-2">
                    {reminders.slice(0, 8).map((r) => (
                      <div key={r.id} className="flex items-start gap-3 rounded-xl border border-line bg-paper/50 p-3">
                        <div className="grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-accent-soft text-accent">
                          <Icon name="calendar" className="h-4 w-4" />
                        </div>
                        <div className="min-w-0 flex-1">
                          <div className="text-xs font-semibold leading-snug text-ink">{r.message}</div>
                          <div className="mt-0.5 text-[11px] text-ink-soft">Due {fmtDate(r.due_date)}</div>
                        </div>
                        <button
                          onClick={() => onReminderDone(r.id)}
                          title="Mark reminder done"
                          className="grid h-6 w-6 shrink-0 place-items-center rounded-md border border-line bg-cream text-ink-soft hover:border-teal hover:text-teal"
                        >
                          <svg viewBox="0 0 24 24" className="h-3.5 w-3.5" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                            <path d="m5 12 4.5 4.5L19 7" />
                          </svg>
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="rounded-2xl border border-line bg-[#f2ede2] p-4">
                <div className="flex items-center gap-2 text-sm font-bold text-ink">
                  <Icon name="pen" className="h-4 w-4 text-accent" />
                  Need to start an essay?
                </div>
                <p className="mt-1.5 text-xs leading-relaxed text-ink-soft">
                  Every essay task in this plan can be drafted in about a minute. I build the first draft from your story, then give rubric feedback.
                </p>
                <button onClick={onGoEssay} className="btn-ghost mt-3 !py-1.5 text-xs">
                  Open Essay Coach <Icon name="arrow" className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
