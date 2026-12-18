export type EducationLevel = "high_school" | "undergrad" | "postgrad" | "any";

export type StudentProfile = {
  name: string;
  age: number;
  grade: string;
  education_level: EducationLevel;
  school: string;
  nationality: string;
  emirate: string;
  languages: string[];
  interests: string[];
  strengths: string[];
  subjects: Record<string, number>;
  goals: string;
  constraints: Record<string, unknown>;
};

export type Student = {
  id: string;
  created_at: string;
  profile: StudentProfile;
  story: string;
};

export type Match = {
  opportunity_id: string;
  title: string;
  org: string;
  type: string;
  deadline: string;
  days_left: number;
  location: string;
  benefits: string;
  source_url: string;
  verified: boolean;
  eligibility: "eligible" | "review" | "ineligible";
  fit_score: number;
  reasons: string[];
  gaps: string[];
  dimensions: Record<string, number>;
  tags: string[];
  effort: number;
  competitiveness: number;
};

export type RoadmapTask = {
  id: string;
  week: number;
  due_date: string;
  title: string;
  detail: string;
  opportunity_id: string | null;
  opportunity_title: string | null;
  category: string;
  done: boolean;
};

export type Roadmap = {
  student_id: string;
  generated_at: string;
  target_opportunities: string[];
  summary: string;
  tasks: RoadmapTask[];
};

export type EssayResult = {
  id: string;
  opportunity_id: string;
  opportunity_title: string;
  draft: string;
  outline: string[];
  feedback: {
    word_count: number;
    strengths: string[];
    improvements: string[];
    rubric: Record<string, number>;
  };
  llm_used: boolean;
};

export type Application = {
  id: string;
  student_id: string;
  opportunity_id: string;
  opportunity_title: string;
  status: string;
  next_step: string;
  notes: string;
  created_at: string;
  updated_at: string;
};

export type Reminder = {
  id: string;
  student_id: string;
  application_id: string | null;
  due_date: string;
  message: string;
  done: boolean;
};

export type Dashboard = {
  student: Student;
  stats: {
    eligible_count: number;
    applications_count: number;
    tasks_total: number;
    tasks_done: number;
    next_deadline_days: number | null;
    next_deadline_title: string | null;
    llm_enabled: boolean;
  };
  matches: Match[];
  roadmap: Roadmap | null;
  applications: Application[];
  reminders: Reminder[];
  latest_essay: EssayResult | null;
  note: string;
};

export type InterviewQuestion = {
  id: string;
  question: string;
  why: string;
};

export type InterviewAnswerResult = {
  question_id: string;
  score: number;
  strengths: string[];
  improvements: string[];
};

export type InterviewEvaluation = {
  total_score: number;
  max_score: number;
  band: string;
  summary: string;
  per_question: InterviewAnswerResult[];
};

export type ToolCall = {
  tool: string;
  args: Record<string, unknown>;
  summary: string;
};

export type AgentReply = {
  reply: string;
  tool_calls: ToolCall[];
  data: Record<string, unknown>;
};

export type Opportunity = {
  id: string;
  title: string;
  org: string;
  type: string;
  description: string;
  fields: string[];
  eligible_nationalities: string[];
  min_age: number;
  max_age: number | null;
  education_levels: string[];
  benefits: string;
  deadline: string;
  location: string;
  url: string;
  source_url: string;
  verified: boolean;
  competitiveness: number;
  effort: number;
  tags: string[];
  requirements: string[];
};
