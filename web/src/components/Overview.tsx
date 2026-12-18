"use client";

import type { Dashboard, Match, RoadmapTask } from "@/lib/types";
import type { Tab } from "./Sidebar";
import { Icon, ScoreRing, SectionHeading, TypeBadge, daysLabel, fmtDate } from "./ui";

function MatchCard({
  match,
  onTrack,
  onDetails,
  onEssay,
}: {
  match: Match;
  onTrack: () => void;
  onDetails: () => void;
  onEssay: () => void;
}) {
  return (
    <div className="card flex flex-col gap-3 p-4">
      <div className="flex items-start gap-3">
        <ScoreRing value={match.fit_score} />
        <div className="min-w-0 flex-1">
          <div className="mb-1 flex flex-wrap items-center gap-1.5">
            <TypeBadge type={match.type} />
            <span className="chip">
              <Icon name="clock" className="h-3 w-3" />
              {daysLabel(match.days_left)}
            </span>
          </div>
          <h3 className="text-[15px] font-bold leading-snug text-ink">{match.title}</h3>
          <p className="text-xs text-ink-soft">{match.org}</p>
        </div>
      </div>
      <p className="text-xs leading-relaxed text-ink-soft">
        <span className="font-semibold text-ink">Benefit:</span> {match.benefits}
      </p>
      <ul className="space-y-1">
        {match.reasons.slice(0, 2).map((r, i) => (
          <li key={i} className="flex gap-1.5 text-xs leading-relaxed text-ink-soft">
            <span className="mt-[7px] h-1 w-1 shrink-0 rounded-full bg-accent" />
            {r}
          </li>
        ))}
      </ul>
      <div className="mt-auto flex flex-wrap items-center gap-2 pt-1">
        <button onClick={onTrack} className="btn-primary !px-3 !py-1.5 text-xs">
          Track
        </button>
        <button onClick={onEssay} className="btn-ghost !px-3 !py-1.5 text-xs">
          Draft essay
        </button>
        <button onClick={onDetails} className="ml-auto inline-flex items-center gap-1 text-xs font-semibold text-ink-soft hover:text-ink">
          Details <Icon name="arrow" className="h-3.5 w-3.5" />
        </button>
      </div>
    </div>
  );
}

function TaskRow({ task, onToggle }: { task: RoadmapTask; onToggle: () => void }) {
  return (
    <div className="flex items-start gap-3 rounded-xl border border-line bg-paper/50 p-3">
      <button
        onClick={onToggle}
        aria-label={task.done ? "Mark task as not done" : "Mark task as done"}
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
        <div className={`text-sm font-semibold leading-snug ${task.done ? "text-ink-soft line-through" : "text-ink"}`}>{task.title}</div>
        <div className="mt-0.5 flex flex-wrap items-center gap-x-2 gap-y-1 text-[11px] text-ink-soft">
          <span className="capitalize">{task.category}</span>
          <span>·</span>
          <span>Due {fmtDate(task.due_date)}</span>
          {task.opportunity_title && (
            <>
              <span>·</span>
              <span className="truncate">{task.opportunity_title}</span>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

export function Overview({
  dash,
  busy,
  onDiscover,
  onBuildRoadmap,
  onGoTab,
  onOpenOpportunities,
  onEssay,
  onTrack,
  onToggleTask,
}: {
  dash: Dashboard;
  busy: string | null;
  onDiscover: () => void;
  onBuildRoadmap: () => void;
  onGoTab: (tab: Tab) => void;
  onOpenOpportunities: (oppId?: string) => void;
  onEssay: (oppId?: string) => void;
  onTrack: (oppId: string) => void;
  onToggleTask: (taskId: string) => void;
}) {
  const p = dash.student.profile;
  const firstName = p.name.split(" ")[0];
  const { stats } = dash;
  const upcomingTasks = (dash.roadmap?.tasks ?? []).filter((t) => !t.done).slice(0, 4);
  const loop = [
    { icon: "compass" as const, title: "Perceive", text: "Reads your profile, grades and story" },
    { icon: "search" as const, title: "Discover", text: "Scores verified opportunities" },
    { icon: "map" as const, title: "Plan", text: "Builds a week-by-week roadmap" },
    { icon: "pen" as const, title: "Act", text: "Drafts essays, tracks applications" },
    { icon: "mic" as const, title: "Track", text: "Mock interviews and reminders" },
  ];

  return (
    <div className="space-y-7">
      {/* Hero */}
      <section className="grid-lines relative overflow-hidden rounded-3xl bg-navy p-6 text-cream md:p-8">
        <div className="pointer-events-none absolute -right-8 -top-10 select-none opacity-[0.09]">
          <span className="arabic text-[190px] font-bold leading-none md:text-[260px]">مساري</span>
        </div>
        <div className="pointer-events-none absolute -bottom-24 right-4 h-56 w-56 rounded-full bg-accent/30 blur-3xl" />
        <div className="relative">
          <div className="mb-3 flex flex-wrap items-center gap-2">
            <span className="rounded-full border border-white/15 bg-white/10 px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.16em] text-gold-soft">
              Youth Opportunity Agent
            </span>
            <span className="rounded-full border border-white/10 px-3 py-1 text-[11px] font-medium text-cream/70">
              {p.grade} · {p.emirate}
            </span>
          </div>
          <h1 className="display max-w-2xl text-4xl leading-[1.05] md:text-5xl">
            Hello, {firstName}. <span className="italic text-gold-soft">Let&apos;s find where you belong.</span>
          </h1>
          <p className="mt-3 max-w-xl text-sm leading-relaxed text-cream/75">
            You have <strong className="font-semibold text-cream">{stats.eligible_count} eligible matches</strong> out of the opportunities I scored against your
            profile. I can turn the best ones into a plan, coach your essays and keep every deadline on your radar.
          </p>
          <div className="mt-5 flex flex-wrap gap-2.5">
            <button onClick={onDiscover} disabled={busy === "discover"} className="inline-flex items-center gap-2 rounded-full bg-cream px-4 py-2 text-sm font-semibold text-ink transition hover:bg-white disabled:opacity-60">
              <Icon name="refresh" className={`h-4 w-4 ${busy === "discover" ? "animate-spin" : ""}`} />
              {busy === "discover" ? "Scoring opportunities…" : "Re-run discovery"}
            </button>
            <button onClick={() => onGoTab("roadmap")} className="inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/5 px-4 py-2 text-sm font-semibold text-cream transition hover:bg-white/10">
              <Icon name="map" className="h-4 w-4" />
              View my roadmap
            </button>
            <button onClick={() => onGoTab("agent")} className="inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/5 px-4 py-2 text-sm font-semibold text-cream transition hover:bg-white/10">
              <Icon name="chat" className="h-4 w-4" />
              Ask Masari
            </button>
          </div>

          <div className="mt-7 grid grid-cols-2 gap-4 border-t border-white/10 pt-5 sm:grid-cols-4">
            <div>
              <div className="display text-3xl">{stats.eligible_count}</div>
              <div className="text-[11px] font-medium text-cream/60">Eligible matches</div>
            </div>
            <div>
              <div className="display text-3xl">
                {stats.tasks_done}
                <span className="text-lg text-cream/50">/{stats.tasks_total}</span>
              </div>
              <div className="text-[11px] font-medium text-cream/60">Plan tasks done</div>
            </div>
            <div>
              <div className="display text-3xl">{stats.applications_count}</div>
              <div className="text-[11px] font-medium text-cream/60">Applications tracked</div>
            </div>
            <div>
              <div className="display text-3xl">{stats.next_deadline_days !== null ? `${stats.next_deadline_days}d` : "—"}</div>
              <div className="truncate text-[11px] font-medium text-cream/60" title={stats.next_deadline_title ?? ""}>
                {stats.next_deadline_title ? `Next: ${stats.next_deadline_title}` : "No upcoming deadline"}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Agent loop */}
      <section className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-5">
        {loop.map((s, i) => (
          <div key={s.title} className="card-flat flex items-start gap-2.5 p-3">
            <div className="grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-paper text-ink-soft">
              <Icon name={s.icon} className="h-4 w-4" />
            </div>
            <div>
              <div className="text-xs font-bold text-ink">
                <span className="mr-1 text-accent">0{i + 1}</span>
                {s.title}
              </div>
              <div className="mt-0.5 text-[11px] leading-snug text-ink-soft">{s.text}</div>
            </div>
          </div>
        ))}
      </section>

      <div className="grid gap-6 xl:grid-cols-[1.65fr_1fr]">
        <section>
          <SectionHeading
            eyebrow="Top matches"
            title="Where you fit best right now"
            action={
              <button onClick={() => onOpenOpportunities()} className="inline-flex items-center gap-1 text-xs font-semibold text-ink-soft hover:text-ink">
                See all {stats.eligible_count} <Icon name="arrow" className="h-3.5 w-3.5" />
              </button>
            }
          />
          {dash.matches.length === 0 ? (
            <div className="card p-6 text-center">
              <p className="text-sm text-ink-soft">No eligible matches yet. Re-run discovery or enrich your profile.</p>
              <button onClick={onDiscover} className="btn-primary mt-3">
                Discover opportunities
              </button>
            </div>
          ) : (
            <div className="grid gap-4 md:grid-cols-2 2xl:grid-cols-3">
              {dash.matches.slice(0, 3).map((m) => (
                <MatchCard
                  key={m.opportunity_id}
                  match={m}
                  onTrack={() => onTrack(m.opportunity_id)}
                  onEssay={() => onEssay(m.opportunity_id)}
                  onDetails={() => onOpenOpportunities(m.opportunity_id)}
                />
              ))}
            </div>
          )}

          <div className="card mt-5 overflow-hidden">
            <div className="flex items-center justify-between gap-3 border-b border-line px-4 py-3">
              <div>
                <div className="eyebrow">Your profile</div>
                <div className="text-sm font-bold">{p.name}</div>
              </div>
              <span className="chip-gold">{dash.student.profile.strengths.length} strengths</span>
            </div>
            <div className="grid gap-4 p-4 md:grid-cols-2">
              <div>
                <div className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-ink-soft">Interests</div>
                <div className="flex flex-wrap gap-1.5">
                  {p.interests.map((x) => (
                    <span key={x} className="chip-accent capitalize">
                      {x}
                    </span>
                  ))}
                </div>
                <div className="mb-1.5 mt-4 text-[11px] font-semibold uppercase tracking-wider text-ink-soft">Goal</div>
                <p className="text-xs leading-relaxed text-ink-soft">{p.goals || "—"}</p>
              </div>
              <div>
                <div className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-ink-soft">Grades</div>
                <div className="space-y-1.5">
                  {Object.entries(p.subjects).map(([subj, score]) => (
                    <div key={subj} className="flex items-center gap-2 text-xs">
                      <span className="w-24 shrink-0 text-ink-soft">{subj}</span>
                      <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-[#efe8da]">
                        <div className="h-full rounded-full bg-teal" style={{ width: `${Math.min(100, score)}%` }} />
                      </div>
                      <span className="w-8 text-right font-semibold text-ink">{score}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </section>

        <section className="space-y-5">
          <div>
            <SectionHeading eyebrow="Next up" title="Your plan this week" />
            {upcomingTasks.length > 0 ? (
              <div className="space-y-2">
                {upcomingTasks.map((t) => (
                  <TaskRow key={t.id} task={t} onToggle={() => onToggleTask(t.id)} />
                ))}
                <button onClick={() => onGoTab("roadmap")} className="btn-ghost w-full !py-2 text-xs">
                  Open full roadmap <Icon name="arrow" className="h-3.5 w-3.5" />
                </button>
              </div>
            ) : (
              <div className="card p-5">
                <p className="text-sm text-ink-soft">
                  {dash.roadmap ? "You're all caught up on tasks — re-run discovery to plan the next step." : "No roadmap yet. I can turn your top matches into a week-by-week plan."}
                </p>
                <button onClick={onBuildRoadmap} disabled={busy === "roadmap"} className="btn-accent mt-3">
                  <Icon name="map" className="h-4 w-4" />
                  {busy === "roadmap" ? "Building plan…" : "Build my roadmap"}
                </button>
              </div>
            )}
          </div>

          <div>
            <SectionHeading eyebrow="Deadlines" title="Reminders" />
            <div className="card divide-y divide-line">
              {dash.reminders.length === 0 ? (
                <p className="p-4 text-sm text-ink-soft">No reminders yet — build a roadmap to activate deadline nudges.</p>
              ) : (
                dash.reminders.slice(0, 5).map((r) => (
                  <div key={r.id} className="flex items-start gap-3 p-3.5">
                    <div className="grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-accent-soft text-accent">
                      <Icon name="calendar" className="h-4 w-4" />
                    </div>
                    <div className="min-w-0">
                      <div className="text-xs font-semibold leading-snug text-ink">{r.message}</div>
                      <div className="mt-0.5 text-[11px] text-ink-soft">Due {fmtDate(r.due_date)}</div>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="rounded-2xl border border-[#e6dcc4] bg-gold-soft/60 p-4">
            <div className="flex items-center gap-2 text-xs font-bold text-[#6f5012]">
              <Icon name="shield" className="h-4 w-4" />
              Honest by design
            </div>
            <p className="mt-1.5 text-xs leading-relaxed text-[#6f5012]/85">{dash.note}</p>
          </div>
        </section>
      </div>
    </div>
  );
}
