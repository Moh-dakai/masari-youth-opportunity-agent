"use client";

import { useEffect, useRef, useState } from "react";
import type { AgentReply, Student, ToolCall } from "@/lib/types";
import { Icon, RichText, SectionHeading, Spinner } from "./ui";

type Msg = { role: "user" | "agent"; text: string; tools?: ToolCall[] };

const SUGGESTIONS = [
  "Find opportunities for me",
  "Build my roadmap",
  "Draft my essay for the Khalifa University scholarship",
  "Run a mock interview for the UAE Space Agency internship",
  "Show my tracker",
];

export function AgentChat({
  student,
  onSend,
}: {
  student: Student;
  onSend: (message: string) => Promise<AgentReply>;
}) {
  const firstName = student.profile.name.split(" ")[0];
  const [messages, setMessages] = useState<Msg[]>([
    {
      role: "agent",
      text: `Marhaba ${firstName}! I'm Masari, your opportunity agent.\nI can discover opportunities, build a roadmap, coach your essay, run a mock interview, and track applications. What should we do first?`,
    },
  ]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);
  const scrollRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, sending]);

  async function send(text: string) {
    const trimmed = text.trim();
    if (!trimmed || sending) return;
    setError(null);
    setInput("");
    setMessages((prev) => [...prev, { role: "user", text: trimmed }]);
    setSending(true);
    try {
      const reply = await onSend(trimmed);
      setMessages((prev) => [...prev, { role: "agent", text: reply.reply, tools: reply.tool_calls }]);
    } catch (e) {
      setError(e instanceof Error ? e.message : "The agent could not reply. Is the backend running?");
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="space-y-4">
      <SectionHeading eyebrow="Agent chat" title="Ask Masari anything" />
      <p className="-mt-2 max-w-2xl text-sm leading-relaxed text-ink-soft">
        Every reply is grounded in your real profile and the opportunity index. When I act, you&apos;ll see the tool call I used — no black box.
      </p>

      <div className="card flex h-[calc(100vh-270px)] min-h-[480px] flex-col overflow-hidden">
        <div className="flex items-center gap-3 border-b border-line bg-paper/50 px-4 py-3">
          <div className="relative">
            <div className="grid h-9 w-9 place-items-center rounded-xl bg-ink text-cream">
              <Icon name="sparkle" className="h-4 w-4" />
            </div>
            <span className="pulse-dot absolute -right-0.5 -top-0.5 h-2.5 w-2.5 rounded-full border-2 border-cream bg-teal" />
          </div>
          <div>
            <div className="text-sm font-bold text-ink">Masari Agent</div>
            <div className="text-[11px] text-ink-soft">Profile-aware · tool-using · logged</div>
          </div>
          <span className="ml-auto chip-teal">Online</span>
        </div>

        <div ref={scrollRef} className="scroll-thin flex-1 space-y-4 overflow-y-auto p-4 md:p-5">
          {messages.map((m, i) => (
            <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
              <div className={`max-w-[88%] md:max-w-[76%] ${m.role === "user" ? "rounded-2xl rounded-br-md bg-ink px-4 py-2.5 text-cream" : "rounded-2xl rounded-bl-md border border-line bg-paper/70 px-4 py-3"}`}>
                {m.role === "agent" && m.tools && m.tools.length > 0 && (
                  <div className="mb-2 flex flex-wrap gap-1.5">
                    {m.tools.map((t, j) => (
                      <span key={j} className="inline-flex items-center gap-1 rounded-full border border-[#d9ead9] bg-teal-soft px-2 py-0.5 text-[10px] font-semibold text-teal" title={t.summary}>
                        <Icon name="sparkle" className="h-2.5 w-2.5" />
                        {t.tool}
                      </span>
                    ))}
                  </div>
                )}
                {m.role === "agent" ? (
                  <RichText text={m.text} />
                ) : (
                  <p className="whitespace-pre-wrap text-sm leading-relaxed">{m.text}</p>
                )}
                {m.role === "agent" && m.tools && m.tools.length > 0 && (
                  <div className="mt-2.5 space-y-1 border-t border-line/80 pt-2">
                    {m.tools.map((t, j) => (
                      <div key={j} className="flex items-start gap-1.5 text-[11px] text-ink-soft">
                        <span className="mt-[6px] h-1 w-1 shrink-0 rounded-full bg-teal" />
                        <span>
                          <span className="font-semibold text-ink">{t.tool}</span> — {t.summary}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}
          {sending && (
            <div className="flex justify-start">
              <div className="inline-flex items-center gap-2 rounded-2xl rounded-bl-md border border-line bg-paper/70 px-4 py-3 text-xs text-ink-soft">
                <Spinner className="h-3.5 w-3.5" /> Masari is thinking and calling tools…
              </div>
            </div>
          )}
          {error && <div className="rounded-xl border border-accent/30 bg-accent-soft px-4 py-2.5 text-xs text-accent">{error}</div>}
          <div ref={bottomRef} />
        </div>

        <div className="border-t border-line bg-cream p-3 md:p-4">
          <div className="scroll-thin mb-2.5 flex gap-1.5 overflow-x-auto pb-1">
            {SUGGESTIONS.map((s) => (
              <button
                key={s}
                onClick={() => void send(s)}
                disabled={sending}
                className="shrink-0 rounded-full border border-line bg-paper/60 px-3 py-1.5 text-[11px] font-medium text-ink-soft transition hover:border-ink/30 hover:text-ink disabled:opacity-50"
              >
                {s}
              </button>
            ))}
          </div>
          <div className="flex items-end gap-2">
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  void send(input);
                }
              }}
              rows={1}
              placeholder="Ask Masari to find, plan, draft, practise or track…"
              className="input max-h-32 min-h-[44px] resize-none py-3"
            />
            <button onClick={() => void send(input)} disabled={sending || !input.trim()} className="btn-accent !h-11 !w-11 !rounded-xl !px-0" aria-label="Send message">
              <Icon name="send" className="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
