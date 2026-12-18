"use client";

import { useEffect, useRef, useState } from "react";
import type { InterviewEvaluation, InterviewQuestion, Match } from "@/lib/types";
import { Icon, ScoreRing, SectionHeading } from "./ui";

export function Interview({
  matches,
  initialOppId,
  busy,
  onStart,
  onEvaluate,
}: {
  matches: Match[];
  initialOppId: string | null;
  busy: string | null;
  onStart: (oppId?: string) => Promise<{ session_id: string; questions: InterviewQuestion[] }>;
  onEvaluate: (oppId: string | undefined, sessionId: string, answers: string[]) => Promise<InterviewEvaluation>;
}) {
  const [oppId, setOppId] = useState<string>(initialOppId || "");
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [questions, setQuestions] = useState<InterviewQuestion[]>([]);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [evaluation, setEvaluation] = useState<InterviewEvaluation | null>(null);
  const [localBusy, setLocalBusy] = useState<"start" | "eval" | null>(null);
  const [error, setError] = useState<string | null>(null);
  const startedFor = useRef<string | null>(null);

  useEffect(() => {
    if (initialOppId && startedFor.current !== initialOppId) {
      startedFor.current = initialOppId;
      setOppId(initialOppId);
      void start(initialOppId);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialOppId]);

  useEffect(() => {
    if (initialOppId === null) startedFor.current = null;
  }, [initialOppId]);

  async function start(selected?: string) {
    setError(null);
    setLocalBusy("start");
    setEvaluation(null);
    setAnswers({});
    try {
      const res = await onStart(selected || undefined);
      setSessionId(res.session_id);
      setQuestions(res.questions);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not start interview");
    } finally {
      setLocalBusy(null);
    }
  }

  async function evaluate() {
    if (!sessionId) return;
    setError(null);
    setLocalBusy("eval");
    try {
      const res = await onEvaluate(oppId || undefined, sessionId, questions.map((q) => answers[q.id] || ""));
      setEvaluation(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not evaluate answers");
    } finally {
      setLocalBusy(null);
    }
  }

  const pct = evaluation && evaluation.max_score ? Math.round((evaluation.total_score / evaluation.max_score) * 100) : 0;
  const targetName = oppId ? matches.find((m) => m.opportunity_id === oppId)?.title : null;
  const loading = localBusy !== null || busy === "interview";

  return (
    <div className="space-y-5">
      <SectionHeading eyebrow="Mock interview" title="Practice the questions that matter" />
      <p className="-mt-2 max-w-2xl text-sm leading-relaxed text-ink-soft">
        Five targeted questions for your chosen opportunity (or general practice). Write your answers the way you would speak them — you&apos;ll get a score and
        specific fixes for each one.
      </p>

      <div className="card flex flex-col gap-3 p-4 md:flex-row md:items-end">
        <div className="flex-1">
          <label className="label">Practice for</label>
          <select value={oppId} onChange={(e) => setOppId(e.target.value)} className="input">
            <option value="">General practice (any opportunity)</option>
            {matches.map((m) => (
              <option key={m.opportunity_id} value={m.opportunity_id}>
                {m.title} — {m.org}
              </option>
            ))}
          </select>
        </div>
        <button
          onClick={() => {
            startedFor.current = oppId || null;
            void start(oppId);
          }}
          disabled={loading}
          className="btn-primary"
        >
          <Icon name="mic" className="h-4 w-4" />
          {localBusy === "start" ? "Preparing questions…" : questions.length ? "Start a new set" : "Start mock interview"}
        </button>
      </div>

      {error && <div className="rounded-xl border border-accent/30 bg-accent-soft px-4 py-3 text-sm text-accent">{error}</div>}

      {questions.length === 0 ? (
        <div className="card flex flex-col items-center justify-center p-10 text-center">
          <div className="grid h-14 w-14 place-items-center rounded-2xl bg-teal-soft text-teal">
            <Icon name="mic" className="h-7 w-7" />
          </div>
          <h3 className="display mt-4 text-2xl">Ready when you are</h3>
          <p className="mt-1 max-w-md text-sm leading-relaxed text-ink-soft">
            Choose an opportunity above and start. Tip: answer each question in 60–120 words with a real example, and finish with a result.
          </p>
          <div className="mt-5 grid max-w-xl gap-2 text-left sm:grid-cols-3">
            {[
              ["S", "Situation", "Where and when? One sentence."],
              ["T", "Task", "What were you responsible for?"],
              ["A R", "Action + Result", "What did you do, and what changed?"],
            ].map(([k, t, d]) => (
              <div key={t} className="rounded-xl border border-line bg-paper/50 p-3">
                <div className="text-xs font-bold text-accent">{k}</div>
                <div className="text-xs font-bold text-ink">{t}</div>
                <div className="mt-0.5 text-[11px] leading-snug text-ink-soft">{d}</div>
              </div>
            ))}
          </div>
        </div>
      ) : (
        <div className="space-y-4">
          {targetName && (
            <div className="flex flex-wrap items-center gap-2 text-xs text-ink-soft">
              <span className="chip-accent">Target</span>
              <span className="font-semibold text-ink">{targetName}</span>
            </div>
          )}
          {questions.map((q, i) => {
            const answer = answers[q.id] || "";
            const words = answer.trim() ? answer.trim().split(/\s+/).length : 0;
            const evalItem = evaluation?.per_question.find((p) => p.question_id === q.id);
            return (
              <div key={q.id} className="card p-4 md:p-5">
                <div className="flex items-start gap-3">
                  <span className="grid h-8 w-8 shrink-0 place-items-center rounded-full bg-ink text-xs font-bold text-cream">Q{i + 1}</span>
                  <div className="min-w-0 flex-1">
                    <div className="text-sm font-bold leading-snug text-ink md:text-[15px]">{q.question}</div>
                    <div className="mt-0.5 text-[11px] italic text-ink-soft">{q.why}</div>
                  </div>
                  {evalItem && (
                    <span className={`shrink-0 rounded-full px-2.5 py-1 text-xs font-bold ${evalItem.score >= 8 ? "bg-teal-soft text-teal" : evalItem.score >= 5 ? "bg-gold-soft text-[#7a5814]" : "bg-accent-soft text-accent"}`}>
                      {evalItem.score}/10
                    </span>
                  )}
                </div>
                <textarea
                  value={answer}
                  onChange={(e) => setAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))}
                  rows={4}
                  className="input mt-3 resize-y leading-relaxed"
                  placeholder="Type your answer the way you'd say it out loud…"
                />
                <div className="mt-1 flex items-center justify-between text-[11px] text-ink-soft">
                  <span>{words} words {words > 0 && words < 30 ? "· aim for 60–120" : ""}</span>
                  <span className="hidden sm:block">{answer.length} chars</span>
                </div>
                {evalItem && (
                  <div className="mt-3 grid gap-3 rounded-xl border border-line bg-paper/50 p-3 md:grid-cols-2">
                    <div>
                      <div className="text-[11px] font-bold uppercase tracking-wider text-teal">Strengths</div>
                      <ul className="mt-1 space-y-1">
                        {evalItem.strengths.map((s, idx) => (
                          <li key={idx} className="flex gap-1.5 text-xs leading-relaxed text-ink-soft">
                            <span className="mt-[6px] h-1.5 w-1.5 shrink-0 rounded-full bg-teal" />
                            {s}
                          </li>
                        ))}
                      </ul>
                    </div>
                    <div>
                      <div className="text-[11px] font-bold uppercase tracking-wider text-accent">Improve</div>
                      <ul className="mt-1 space-y-1">
                        {evalItem.improvements.map((s, idx) => (
                          <li key={idx} className="flex gap-1.5 text-xs leading-relaxed text-ink-soft">
                            <span className="mt-[6px] h-1.5 w-1.5 shrink-0 rounded-full bg-accent" />
                            {s}
                          </li>
                        ))}
                      </ul>
                    </div>
                  </div>
                )}
              </div>
            );
          })}

          {!evaluation && (
            <div className="flex flex-wrap items-center gap-3">
              <button onClick={evaluate} disabled={loading} className="btn-accent">
                <Icon name="sparkle" className="h-4 w-4" />
                {localBusy === "eval" ? "Scoring your answers…" : "Evaluate my answers"}
              </button>
              <span className="text-xs text-ink-soft">Not every question needs a perfect answer — a blank one just scores zero.</span>
            </div>
          )}

          {evaluation && (
            <div className="fade-up card overflow-hidden">
              <div className="flex flex-col gap-4 bg-navy p-5 text-cream md:flex-row md:items-center md:p-6">
                <div className="flex items-center gap-4">
                  <div className="rounded-full bg-cream p-1.5">
                    <ScoreRing value={pct} size={68} label={`${evaluation.total_score}`} />
                  </div>
                  <div>
                    <div className="text-[11px] font-semibold uppercase tracking-[0.16em] text-gold-soft">Interview feedback</div>
                    <div className="display text-3xl">
                      {evaluation.band} <span className="text-lg text-cream/55">· {evaluation.total_score}/{evaluation.max_score}</span>
                    </div>
                    <p className="mt-1 max-w-xl text-sm leading-relaxed text-cream/80">{evaluation.summary}</p>
                  </div>
                </div>
                <button
                  onClick={() => {
                    setEvaluation(null);
                    setAnswers({});
                    setQuestions([]);
                    setSessionId(null);
                  }}
                  className="ml-auto inline-flex shrink-0 items-center gap-2 rounded-full border border-white/20 bg-white/5 px-4 py-2 text-xs font-semibold text-cream hover:bg-white/10"
                >
                  <Icon name="refresh" className="h-3.5 w-3.5" /> Practice again
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
