"use client";

import type { Student } from "@/lib/types";
import { Icon, type IconName } from "./ui";

export type Tab = "overview" | "opportunities" | "roadmap" | "essay" | "interview" | "tracker" | "agent";

export const TABS: { id: Tab; label: string; icon: IconName; hint: string }[] = [
  { id: "overview", label: "Overview", icon: "compass", hint: "Your profile at a glance" },
  { id: "opportunities", label: "Opportunities", icon: "search", hint: "Matched & explained" },
  { id: "roadmap", label: "Roadmap", icon: "map", hint: "Your week-by-week plan" },
  { id: "essay", label: "Essay Coach", icon: "pen", hint: "Draft + rubric feedback" },
  { id: "interview", label: "Mock Interview", icon: "mic", hint: "Practice & get scored" },
  { id: "tracker", label: "Tracker", icon: "check", hint: "Applications & reminders" },
  { id: "agent", label: "Ask Masari", icon: "chat", hint: "Your agent, on call" },
];

function initials(name: string) {
  return name
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase())
    .join("");
}

export function Sidebar({
  student,
  active,
  onChange,
  onNewProfile,
  matchCount,
}: {
  student: Student | null;
  active: Tab;
  onChange: (tab: Tab) => void;
  onNewProfile: () => void;
  matchCount: number;
}) {
  return (
    <aside className="relative z-20 border-b border-line bg-cream/85 backdrop-blur lg:sticky lg:top-0 lg:h-screen lg:border-r lg:border-b-0">
      <div className="flex h-full flex-col gap-4 p-4 lg:gap-5 lg:p-5">
        <div className="flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="grid h-10 w-10 place-items-center rounded-xl bg-ink text-cream shadow-sm">
              <Icon name="sparkle" className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-baseline gap-2">
                <span className="display text-2xl leading-none">Masari</span>
                <span className="arabic text-sm font-bold text-accent">مساري</span>
              </div>
              <div className="text-[11px] font-medium text-ink-soft">Your youth opportunity agent</div>
            </div>
          </div>
          <button onClick={onNewProfile} className="btn-ghost !px-3 !py-1.5 text-xs lg:hidden">
            <Icon name="plus" className="h-3.5 w-3.5" />
            New
          </button>
        </div>

        {student && (
          <div className="hidden rounded-2xl border border-line bg-paper/70 p-4 lg:block">
            <div className="flex items-center gap-3">
              <div className="grid h-11 w-11 shrink-0 place-items-center rounded-full bg-ink text-sm font-bold text-cream">
                {initials(student.profile.name)}
              </div>
              <div className="min-w-0">
                <div className="truncate text-sm font-bold text-ink">{student.profile.name}</div>
                <div className="truncate text-xs text-ink-soft">
                  {student.profile.grade} · {student.profile.school || student.profile.emirate}
                </div>
              </div>
            </div>
            <div className="mt-3 flex flex-wrap gap-1.5">
              <span className="chip">{student.profile.age} yrs</span>
              <span className="chip">{student.profile.nationality}</span>
              <span className="chip">{matchCount} matches</span>
            </div>
          </div>
        )}

        <nav className="scroll-thin -mx-1 flex gap-1.5 overflow-x-auto px-1 pb-1 lg:mx-0 lg:flex-1 lg:flex-col lg:overflow-visible lg:px-0">
          {TABS.map((t) => {
            const isActive = active === t.id;
            return (
              <button
                key={t.id}
                onClick={() => onChange(t.id)}
                className={`group flex shrink-0 items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm font-semibold transition lg:w-full ${
                  isActive ? "bg-ink text-cream shadow-sm" : "text-ink-soft hover:bg-[#f0eadf] hover:text-ink"
                }`}
              >
                <Icon name={t.icon} className={`h-[17px] w-[17px] ${isActive ? "text-gold-soft" : "text-ink-soft group-hover:text-ink"}`} />
                <span className="whitespace-nowrap">{t.label}</span>
                {t.id === "opportunities" && matchCount > 0 && (
                  <span
                    className={`ml-auto hidden rounded-full px-2 py-0.5 text-[10px] font-bold lg:inline ${
                      isActive ? "bg-white/15 text-cream" : "bg-[#efe8da] text-ink-soft"
                    }`}
                  >
                    {matchCount}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        <div className="hidden lg:block">
          <button onClick={onNewProfile} className="btn-ghost w-full">
            <Icon name="plus" className="h-4 w-4" />
            New student profile
          </button>
          <p className="mt-3 px-1 text-[11px] leading-relaxed text-ink-soft">
            Demo index of {`seed`} opportunities. Every entry links to its official source — verify dates before applying.
          </p>
        </div>
      </div>
    </aside>
  );
}
