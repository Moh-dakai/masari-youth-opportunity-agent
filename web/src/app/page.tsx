"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { AgentChat } from "@/components/AgentChat";
import { EssayCoach } from "@/components/EssayCoach";
import { Interview } from "@/components/Interview";
import { NewProfileModal } from "@/components/NewProfileModal";
import { Opportunities } from "@/components/Opportunities";
import { Overview } from "@/components/Overview";
import { Roadmap } from "@/components/Roadmap";
import { Sidebar, TABS, type Tab } from "@/components/Sidebar";
import { Tracker } from "@/components/Tracker";
import { Icon, Spinner } from "@/components/ui";
import { ApiError, api } from "@/lib/api";
import type {
  AgentReply,
  Dashboard,
  EssayResult,
  InterviewEvaluation,
  InterviewQuestion,
  StudentProfile,
} from "@/lib/types";

type Toast = { text: string; error?: boolean };

export default function Home() {
  const [tab, setTab] = useState<Tab>("overview");
  const [dash, setDash] = useState<Dashboard | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [selectedOpp, setSelectedOpp] = useState<string | null>(null);
  const [essayOpp, setEssayOpp] = useState<string | null>(null);
  const [interviewOpp, setInterviewOpp] = useState<string | null>(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [toast, setToast] = useState<Toast | null>(null);
  const toastTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const notify = useCallback((text: string, error = false) => {
    setToast({ text, error });
    if (toastTimer.current) clearTimeout(toastTimer.current);
    toastTimer.current = setTimeout(() => setToast(null), 3600);
  }, []);

  const loadFor = useCallback(async (studentId: string) => {
    const d = await api.dashboard(studentId);
    setDash(d);
    return d;
  }, []);

  const load = useCallback(async () => {
    setLoading(true);
    setLoadError(null);
    try {
      const demo = await api.demoStudent();
      await loadFor(demo.id);
    } catch (e) {
      const msg = e instanceof ApiError ? e.message : e instanceof Error ? e.message : "Unknown error";
      setLoadError(msg);
    } finally {
      setLoading(false);
    }
  }, [loadFor]);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const demo = await api.demoStudent();
        const d = await api.dashboard(demo.id);
        if (!cancelled) {
          setDash(d);
          setLoading(false);
        }
      } catch (e) {
        if (!cancelled) {
          setLoadError(e instanceof Error ? e.message : "Unknown error");
          setLoading(false);
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const refresh = useCallback(async () => {
    if (!dash) return;
    await loadFor(dash.student.id);
  }, [dash, loadFor]);

  const guard = useCallback(
    async (key: string, fn: () => Promise<void>) => {
      if (busy) return;
      setBusy(key);
      try {
        await fn();
      } catch (e) {
        notify(e instanceof Error ? e.message : "Something went wrong", true);
      } finally {
        setBusy(null);
      }
    },
    [busy, notify],
  );

  const studentId = dash?.student.id ?? "";

  const handleDiscover = () =>
    guard("discover", async () => {
      const matches = await api.discover(studentId, 8);
      await refresh();
      setTab("opportunities");
      notify(`${matches.length} eligible matches scored — every reason is shown.`);
    });

  const handleBuildRoadmap = () =>
    guard("roadmap", async () => {
      const r = await api.buildRoadmap(studentId, 4);
      await refresh();
      notify(`Roadmap ready: ${r.tasks.length} tasks across ${r.target_opportunities.length} opportunities.`);
    });

  const handleToggleTask = async (taskId: string) => {
    try {
      await api.toggleTask(studentId, taskId);
      await refresh();
    } catch (e) {
      notify(e instanceof Error ? e.message : "Could not update task", true);
    }
  };

  const handleReminderDone = async (reminderId: string) => {
    try {
      await api.completeReminder(studentId, reminderId);
      await refresh();
      notify("Reminder cleared.");
    } catch (e) {
      notify(e instanceof Error ? e.message : "Could not update reminder", true);
    }
  };

  const handleTrack = (oppId: string) =>
    guard("track", async () => {
      await api.createApplication(studentId, oppId, "exploring", "Review requirements and gather documents");
      await refresh();
      notify("Added to your tracker — next step: review requirements.");
    });

  const handleUpdateStatus = async (appId: string, status: string) => {
    try {
      await api.updateApplication(appId, { status, next_step: status === "submitted" ? "Wait for confirmation / interview invite" : undefined });
      await refresh();
    } catch (e) {
      notify(e instanceof Error ? e.message : "Could not update status", true);
    }
  };

  const handleGenerateEssay = async (oppId: string, story: string): Promise<EssayResult> => {
    setBusy("essay");
    try {
      const result = await api.essay(studentId, oppId, story);
      setEssayOpp(oppId);
      try {
        await refresh();
      } catch {
        /* the draft is still shown locally even if the dashboard refresh fails */
      }
      notify(`Draft ready: ${result.feedback.word_count} words with rubric feedback.`);
      return result;
    } catch (e) {
      notify(e instanceof Error ? e.message : "Could not draft essay", true);
      throw e;
    } finally {
      setBusy(null);
    }
  };

  const handleStartInterview = async (oppId?: string): Promise<{ session_id: string; questions: InterviewQuestion[] }> => {
    setBusy("interview");
    try {
      const res = await api.startInterview(studentId, oppId);
      setInterviewOpp(oppId ?? null);
      return res;
    } finally {
      setBusy(null);
    }
  };

  const handleEvaluateInterview = async (oppId: string | undefined, sessionId: string, answers: string[]): Promise<InterviewEvaluation> => {
    setBusy("interview");
    try {
      const res = await api.evaluateInterview(studentId, answers, oppId, sessionId);
      await refresh();
      notify(`${res.band}: ${res.total_score}/${res.max_score} — review the per-question feedback.`);
      return res;
    } finally {
      setBusy(null);
    }
  };

  const handleSendChat = async (message: string): Promise<AgentReply> => {
    const reply = await api.chat(studentId, message);
    try {
      await refresh();
    } catch {
      /* keep the reply visible even if refresh fails */
    }
    return reply;
  };

  const handleCreateProfile = async (profile: StudentProfile, story: string) => {
    setBusy("create");
    try {
      const created = await api.createStudent(profile, story);
      await api.discover(created.id, 8);
      await api.buildRoadmap(created.id, 4);
      await loadFor(created.id);
      setTab("overview");
      setSelectedOpp(null);
      setEssayOpp(null);
      setInterviewOpp(null);
      notify(`Welcome ${profile.name.split(" ")[0]} — matches and roadmap are ready.`);
    } finally {
      setBusy(null);
    }
  };

  const currentTab = useMemo(() => TABS.find((t) => t.id === tab) ?? TABS[0], [tab]);

  const goTab = (next: Tab) => {
    setTab(next);
  };

  const openOpportunities = (oppId?: string) => {
    setSelectedOpp(oppId ?? null);
    setTab("opportunities");
  };

  const openEssay = (oppId?: string) => {
    setEssayOpp(oppId ?? null);
    setTab("essay");
  };

  const openInterview = (oppId?: string) => {
    setInterviewOpp(oppId ?? null);
    setTab("interview");
  };

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[280px_minmax(0,1fr)]">
      <Sidebar
        student={dash?.student ?? null}
        active={tab}
        onChange={goTab}
        onNewProfile={() => setModalOpen(true)}
        matchCount={dash?.stats.eligible_count ?? 0}
      />

      <main className="min-w-0 px-4 py-5 md:px-7 md:py-7">
        <div className="mx-auto max-w-[1400px]">
          {loading ? (
            <div className="flex min-h-[70vh] flex-col items-center justify-center gap-3 text-center">
              <div className="grid h-14 w-14 place-items-center rounded-2xl bg-ink text-cream">
                <Icon name="sparkle" className="h-7 w-7" />
              </div>
              <div className="display text-3xl">Waking Masari…</div>
              <div className="inline-flex items-center gap-2 text-sm text-ink-soft">
                <Spinner /> Loading your profile, matches and roadmap
              </div>
            </div>
          ) : loadError ? (
            <div className="flex min-h-[70vh] items-center justify-center">
              <div className="card max-w-lg p-6 text-center">
                <div className="mx-auto grid h-12 w-12 place-items-center rounded-2xl bg-accent-soft text-accent">
                  <Icon name="shield" className="h-6 w-6" />
                </div>
                <h1 className="display mt-3 text-3xl">I can&apos;t reach the Masari agent API</h1>
                <p className="mt-2 text-sm leading-relaxed text-ink-soft">
                  Start the backend on port 8000, then retry. From <code className="rounded bg-paper px-1.5 py-0.5 text-xs">masari/agent</code> run:
                </p>
                <pre className="mt-3 overflow-x-auto rounded-xl bg-navy p-3 text-left text-xs text-cream">uv sync
uv run python -m masari_agent</pre>
                <p className="mt-2 text-[11px] text-ink-soft">Error: {loadError}</p>
                <button onClick={() => void load()} className="btn-primary mt-4">
                  <Icon name="refresh" className="h-4 w-4" /> Retry
                </button>
              </div>
            </div>
          ) : dash ? (
            <>
              <header className="mb-5 flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="eyebrow mb-0.5">Masari workspace</div>
                  <h1 className="text-lg font-bold text-ink">{currentTab.label}</h1>
                  <p className="text-xs text-ink-soft">{currentTab.hint}</p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="chip">
                    <Icon name="sparkle" className="h-3 w-3" />
                    {dash.stats.llm_enabled ? "LLM upgrade on" : "Offline reasoning mode"}
                  </span>
                  <button onClick={() => setModalOpen(true)} className="btn-ghost !px-3 !py-1.5 text-xs">
                    <Icon name="plus" className="h-3.5 w-3.5" /> New profile
                  </button>
                </div>
              </header>

              <div key={tab} className="fade-up">
                {tab === "overview" && (
                  <Overview
                    dash={dash}
                    busy={busy}
                    onDiscover={handleDiscover}
                    onBuildRoadmap={handleBuildRoadmap}
                    onGoTab={goTab}
                    onOpenOpportunities={openOpportunities}
                    onEssay={openEssay}
                    onTrack={handleTrack}
                    onToggleTask={handleToggleTask}
                  />
                )}
                {tab === "opportunities" && (
                  <Opportunities
                    matches={dash.matches}
                    selectedId={selectedOpp}
                    onSelect={setSelectedOpp}
                    onTrack={handleTrack}
                    onEssay={openEssay}
                    onInterview={openInterview}
                    onDiscover={handleDiscover}
                    busy={busy}
                  />
                )}
                {tab === "roadmap" && (
                  <Roadmap
                    roadmap={dash.roadmap}
                    reminders={dash.reminders}
                    busy={busy}
                    onBuild={handleBuildRoadmap}
                    onToggle={handleToggleTask}
                    onReminderDone={handleReminderDone}
                    onGoEssay={() => openEssay(dash.roadmap?.target_opportunities[0])}
                  />
                )}
                {tab === "essay" && (
                  <EssayCoach
                    key={dash.student.id}
                    student={dash.student}
                    matches={dash.matches}
                    initialOppId={essayOpp}
                    initialResult={dash.latest_essay}
                    busy={busy}
                    onGenerate={handleGenerateEssay}
                  />
                )}
                {tab === "interview" && (
                  <Interview
                    key={interviewOpp ?? "general"}
                    matches={dash.matches}
                    initialOppId={interviewOpp}
                    busy={busy}
                    onStart={handleStartInterview}
                    onEvaluate={handleEvaluateInterview}
                  />
                )}
                {tab === "tracker" && (
                  <Tracker
                    matches={dash.matches}
                    applications={dash.applications}
                    reminders={dash.reminders}
                    busy={busy}
                    onAdd={handleTrack}
                    onUpdateStatus={handleUpdateStatus}
                    onReminderDone={handleReminderDone}
                    onGoEssay={openEssay}
                  />
                )}
                {tab === "agent" && <AgentChat key={dash.student.id} student={dash.student} onSend={handleSendChat} />}
              </div>
            </>
          ) : null}
        </div>
      </main>

      <NewProfileModal open={modalOpen} busy={busy === "create"} onClose={() => setModalOpen(false)} onCreate={handleCreateProfile} />

      {toast && (
        <div
          className={`fade-up fixed bottom-4 left-1/2 z-[60] -translate-x-1/2 rounded-full px-4 py-2.5 text-sm font-semibold shadow-lg md:left-auto md:right-6 md:translate-x-0 ${
            toast.error ? "bg-accent text-white" : "bg-ink text-cream"
          }`}
          role="status"
        >
          {toast.text}
        </div>
      )}
    </div>
  );
}
