"use client";

import { useState } from "react";
import type { EducationLevel, StudentProfile } from "@/lib/types";
import { Icon, Spinner } from "./ui";

const SAMPLE = {
  name: "Yousef Hassan",
  age: "16",
  grade: "Grade 11",
  education_level: "high_school" as EducationLevel,
  school: "GEMS Modern Academy",
  nationality: "Egypt",
  emirate: "Dubai",
  interests: "computer science, ai, robotics, entrepreneurship",
  strengths: "hackathon winner, public speaking, built a school attendance app",
  subjects: "Mathematics: 94\nPhysics: 88\nComputer Science: 96\nEnglish: 86",
  goals: "Study computer science and build AI tools that help small businesses in the region.",
  story:
    "I built a simple attendance app for my school after watching teachers spend 10 minutes every lesson calling names. It saved my class about two hours a week, and two other schools asked to use it. I love building things people actually use, and I want to study computer science to go much further.",
};

export function NewProfileModal({
  open,
  busy,
  onClose,
  onCreate,
}: {
  open: boolean;
  busy: boolean;
  onClose: () => void;
  onCreate: (profile: StudentProfile, story: string) => Promise<void>;
}) {
  const [name, setName] = useState("");
  const [age, setAge] = useState("16");
  const [grade, setGrade] = useState("Grade 11");
  const [educationLevel, setEducationLevel] = useState<EducationLevel>("high_school");
  const [school, setSchool] = useState("");
  const [nationality, setNationality] = useState("United Arab Emirates");
  const [emirate, setEmirate] = useState("Dubai");
  const [interests, setInterests] = useState("");
  const [strengths, setStrengths] = useState("");
  const [subjectsText, setSubjectsText] = useState("Mathematics: 90\nPhysics: 85\nEnglish: 85");
  const [goals, setGoals] = useState("");
  const [story, setStory] = useState("");
  const [error, setError] = useState<string | null>(null);

  if (!open) return null;

  function fillSample() {
    setName(SAMPLE.name);
    setAge(SAMPLE.age);
    setGrade(SAMPLE.grade);
    setEducationLevel(SAMPLE.education_level);
    setSchool(SAMPLE.school);
    setNationality(SAMPLE.nationality);
    setEmirate(SAMPLE.emirate);
    setInterests(SAMPLE.interests);
    setStrengths(SAMPLE.strengths);
    setSubjectsText(SAMPLE.subjects);
    setGoals(SAMPLE.goals);
    setStory(SAMPLE.story);
    setError(null);
  }

  function parseSubjects(raw: string): Record<string, number> {
    const out: Record<string, number> = {};
    for (const line of raw.split(/\n|,/)) {
      const parts = line.split(/[:\-–]/);
      if (parts.length < 2) continue;
      const key = parts[0].trim();
      const val = parseFloat(parts.slice(1).join(" ").trim());
      if (key && Number.isFinite(val)) out[key] = Math.max(0, Math.min(100, val));
    }
    return out;
  }

  async function submit() {
    setError(null);
    const ageNum = parseInt(age, 10);
    if (!name.trim()) return setError("Please add the student's name.");
    if (!Number.isFinite(ageNum) || ageNum < 10 || ageNum > 35) return setError("Age must be between 10 and 35.");
    const subjects = parseSubjects(subjectsText);
    if (Object.keys(subjects).length === 0) return setError("Add at least one subject as 'Subject: score' (e.g. Mathematics: 95).");
    const profile: StudentProfile = {
      name: name.trim(),
      age: ageNum,
      grade: grade.trim() || "Grade 11",
      education_level: educationLevel,
      school: school.trim(),
      nationality: nationality.trim() || "United Arab Emirates",
      emirate: emirate.trim() || "Dubai",
      languages: ["Arabic", "English"],
      interests: interests.split(",").map((s) => s.trim().toLowerCase()).filter(Boolean),
      strengths: strengths.split(",").map((s) => s.trim()).filter(Boolean),
      subjects,
      goals: goals.trim(),
      constraints: { needs_funding: true, willing_to_relocate: true },
    };
    try {
      await onCreate(profile, story.trim());
      onClose();
      setName("");
      setSchool("");
      setInterests("");
      setStrengths("");
      setGoals("");
      setStory("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not create profile");
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-ink/45 p-4 backdrop-blur-sm" role="dialog" aria-modal="true">
      <div className="card scroll-thin max-h-[92vh] w-full max-w-2xl overflow-y-auto p-5 md:p-6">
        <div className="mb-4 flex items-start justify-between gap-3">
          <div>
            <div className="eyebrow mb-1">New profile</div>
            <h2 className="display text-3xl">Let&apos;s meet the student</h2>
            <p className="mt-1 text-sm text-ink-soft">Masari scores every opportunity against this profile — the more honest, the better the matches.</p>
          </div>
          <button onClick={onClose} className="grid h-8 w-8 shrink-0 place-items-center rounded-full border border-line text-ink-soft hover:text-ink" aria-label="Close">
            <Icon name="close" className="h-4 w-4" />
          </button>
        </div>

        <div className="mb-4 flex flex-wrap items-center gap-2">
          <button onClick={fillSample} className="btn-ghost !px-3 !py-1.5 text-xs">
            <Icon name="sparkle" className="h-3.5 w-3.5" /> Try a sample profile
          </button>
          <span className="text-[11px] text-ink-soft">Fills a realistic second persona you can demo side-by-side with Mariam.</span>
        </div>

        <div className="grid gap-3 md:grid-cols-2">
          <div>
            <label className="label">Full name</label>
            <input value={name} onChange={(e) => setName(e.target.value)} className="input" placeholder="e.g. Layla Ahmed" />
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="label">Age</label>
              <input value={age} onChange={(e) => setAge(e.target.value)} className="input" inputMode="numeric" />
            </div>
            <div>
              <label className="label">Grade</label>
              <input value={grade} onChange={(e) => setGrade(e.target.value)} className="input" />
            </div>
            <div>
              <label className="label">Level</label>
              <select value={educationLevel} onChange={(e) => setEducationLevel(e.target.value as EducationLevel)} className="input !px-2">
                <option value="high_school">High school</option>
                <option value="undergrad">Undergrad</option>
                <option value="postgrad">Postgrad</option>
              </select>
            </div>
          </div>
          <div>
            <label className="label">School / university</label>
            <input value={school} onChange={(e) => setSchool(e.target.value)} className="input" placeholder="School name" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="label">Nationality</label>
              <input value={nationality} onChange={(e) => setNationality(e.target.value)} className="input" />
            </div>
            <div>
              <label className="label">Emirate</label>
              <input value={emirate} onChange={(e) => setEmirate(e.target.value)} className="input" />
            </div>
          </div>
          <div className="md:col-span-2">
            <label className="label">Interests (comma separated)</label>
            <input value={interests} onChange={(e) => setInterests(e.target.value)} className="input" placeholder="aerospace, engineering, mathematics" />
          </div>
          <div className="md:col-span-2">
            <label className="label">Strengths & experience (comma separated)</label>
            <input value={strengths} onChange={(e) => setStrengths(e.target.value)} className="input" placeholder="physics olympiad finalist, team leadership" />
          </div>
          <div>
            <label className="label">Subjects & scores (one per line, Subject: score)</label>
            <textarea value={subjectsText} onChange={(e) => setSubjectsText(e.target.value)} rows={4} className="input resize-y !text-xs leading-relaxed" />
          </div>
          <div>
            <label className="label">Goal</label>
            <textarea value={goals} onChange={(e) => setGoals(e.target.value)} rows={4} className="input resize-y" placeholder="What do you want to study and become?" />
          </div>
          <div className="md:col-span-2">
            <label className="label">Your story (a real moment that shapes your application)</label>
            <textarea value={story} onChange={(e) => setStory(e.target.value)} rows={3} className="input resize-y" placeholder="A specific moment, project or challenge that set your direction…" />
          </div>
        </div>

        {error && <div className="mt-4 rounded-xl border border-accent/30 bg-accent-soft px-3 py-2 text-xs font-medium text-accent">{error}</div>}

        <div className="mt-5 flex flex-wrap items-center justify-end gap-2">
          <button onClick={onClose} className="btn-ghost">
            Cancel
          </button>
          <button onClick={submit} disabled={busy} className="btn-accent">
            {busy ? <Spinner className="h-3.5 w-3.5" /> : <Icon name="sparkle" className="h-4 w-4" />}
            {busy ? "Scoring opportunities…" : "Create profile & find matches"}
          </button>
        </div>
      </div>
    </div>
  );
}
