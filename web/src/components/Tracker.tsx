"use client";

import { useMemo, useState } from "react";
import type { Application, Match, Reminder } from "@/lib/types";
import { Icon, SectionHeading, StatusBadge, fmtDate } from "./ui";

const STATUSES = ["exploring", "preparing", "drafting", "submitted", "interview", "offer", "closed"];

export function Tracker({
  matches,
  applications,
  reminders,
  busy,
  onAdd,
  onUpdateStatus,
  onReminderDone,
  onGoEssay,
}: {
  matches: Match[];
  applications: Application[];
  reminders: Reminder[];
  busy: string | null;
  onAdd: (oppId: string) => Promise<void>;
  onUpdateStatus: (appId: string, status: string) => Promise<void>;
  onReminderDone: (reminderId: string) => Promise<void>;
  onGoEssay: (oppId?: string) => void;
}) {
  const [addOpp, setAddOpp] = useState("");
  const trackedIds = useMemo(() => new Set(applications.map((a) => a.opportunity_id)), [applications]);
  const available = matches.filter((m) => !trackedIds.has(m.opportunity_id));

  const counts = useMemo(() => {
    const c: Record<string, number> = {};
    for (const a of applications) c[a.status] = (c[a.status] || 0) + 1;
    return c;
  }, [applications]);

  return (
    <div className="space-y-5">
      <SectionHeading eyebrow="Tracker" title="Every application, one calm place" />

      <div className="card flex flex-col gap-3 p-4 md:flex-row md:items-end">
        <div className="flex-1">
          <label className="label">Add an opportunity to track</label>
          <select value={addOpp} onChange={(e) => setAddOpp(e.target.value)} className="input">
            <option value="">Select an opportunity…</option>
            {available.map((m) => (
              <option key={m.opportunity_id} value={m.opportunity_id}>
                {m.title} — {m.org} ({m.days_left}d left)
              </option>
            ))}
          </select>
        </div>
        <button
          onClick={async () => {
            if (!addOpp) return;
            await onAdd(addOpp);
            setAddOpp("");
          }}
          disabled={!addOpp || busy === "track"}
          className="btn-primary"
        >
          <Icon name="plus" className="h-4 w-4" />
          {busy === "track" ? "Adding…" : "Track application"}
        </button>
      </div>

      <div className="flex flex-wrap gap-2">
        {STATUSES.filter((s) => counts[s]).map((s) => (
          <div key={s} className="card-flat flex items-center gap-2 px-3 py-2">
            <StatusBadge status={s} />
            <span className="text-xs font-bold text-ink">{counts[s]}</span>
          </div>
        ))}
      </div>

      <div className="grid gap-6 xl:grid-cols-[1.65fr_1fr]">
        <div className="space-y-3">
          {applications.length === 0 ? (
            <div className="card flex flex-col items-center justify-center p-10 text-center">
              <div className="grid h-12 w-12 place-items-center rounded-2xl bg-paper text-ink-soft">
                <Icon name="check" className="h-6 w-6" />
              </div>
              <h3 className="display mt-3 text-2xl">Nothing tracked yet</h3>
              <p className="mt-1 max-w-sm text-sm leading-relaxed text-ink-soft">
                Add an opportunity above, or press <strong className="text-ink">Track</strong> on any match. I&apos;ll keep the status, next step and deadlines
                together.
              </p>
            </div>
          ) : (
            applications.map((a) => (
              <div key={a.id} className="card p-4">
                <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                  <div className="min-w-0">
                    <div className="mb-1.5 flex flex-wrap items-center gap-2">
                      <StatusBadge status={a.status} />
                      <span className="text-[11px] text-ink-soft">Updated {fmtDate(a.updated_at)}</span>
                    </div>
                    <h3 className="text-[15px] font-bold leading-snug text-ink">{a.opportunity_title}</h3>
                    {a.next_step && <p className="mt-1 text-xs leading-relaxed text-ink-soft">Next: {a.next_step}</p>}
                  </div>
                  <select
                    value={a.status}
                    onChange={(e) => onUpdateStatus(a.id, e.target.value)}
                    className="input !w-auto !py-1.5 text-xs capitalize"
                    aria-label={`Status for ${a.opportunity_title}`}
                  >
                    {STATUSES.map((s) => (
                      <option key={s} value={s}>
                        {s}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="mt-3 flex flex-wrap gap-2 border-t border-line pt-3">
                  <button onClick={() => onGoEssay(a.opportunity_id)} className="btn-ghost !px-3 !py-1.5 text-xs">
                    <Icon name="pen" className="h-3.5 w-3.5" /> Essay coach
                  </button>
                  {a.status !== "submitted" && (
                    <button onClick={() => onUpdateStatus(a.id, "submitted")} className="btn-ghost !px-3 !py-1.5 text-xs">
                      <Icon name="check" className="h-3.5 w-3.5" /> Mark submitted
                    </button>
                  )}
                </div>
              </div>
            ))
          )}
        </div>

        <div>
          <div className="card p-4">
            <div className="mb-3 flex items-center justify-between">
              <div>
                <div className="eyebrow">Never miss it</div>
                <div className="text-sm font-bold">Deadline reminders</div>
              </div>
              <span className="chip-gold">{reminders.length}</span>
            </div>
            {reminders.length === 0 ? (
              <p className="text-sm leading-relaxed text-ink-soft">
                No active reminders. Build a roadmap and Masari will place submit and essay reminders around each deadline.
              </p>
            ) : (
              <div className="space-y-2">
                {reminders.map((r) => (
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
                      title="Mark done"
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
        </div>
      </div>
    </div>
  );
}
