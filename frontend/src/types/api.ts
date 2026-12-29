// Mirrors the backend's Pydantic schemas (backend/app/schemas).

export type BlockState = "planned" | "done" | "skipped";

export type Category =
  | "school"
  | "work"
  | "career"
  | "gym"
  | "health"
  | "nutrition"
  | "rest"
  | "social"
  | "life"
  | "admin"
  | "travel"
  | "other";

export interface User {
  id: string;
  email: string;
  display_name: string;
}

export interface Block {
  id: string;
  day: string;
  title: string;
  category: Category;
  start_min: number;
  end_min: number;
  notes: string | null;
  is_optional: boolean;
  needs_photo: boolean;
  state: BlockState;
  photo_id: string | null;
  completed_at: string | null;
  source: string;
}

export interface DaySummary {
  day: string;
  score: number;
  rings: { body: number; mind: number; life: number };
  water_quarters: number;
  water_goal_quarters: number;
  recovered: boolean;
  blocks: Block[];
}

export interface ImportResult {
  imported: number;
  days: string[];
  warnings: { line: number; message: string; row_skipped: boolean }[];
}

export interface NewBlock {
  day: string;
  title: string;
  category: Category;
  start_min: number;
  end_min: number;
  notes?: string | null;
  is_optional?: boolean;
}

export interface Firefly {
  id: string;
  day: string;
  title: string;
  caption: string | null;
  is_favorite: boolean;
  is_archived: boolean;
  created_at: string;
  photo_ids: string[];
  media: { id: string; content_type: string }[];
}

export interface ApiToken {
  id: string;
  name: string;
  prefix: string;
  created_at: string;
  last_used_at: string | null;
}

export interface NewApiToken extends ApiToken {
  token: string;
}

export interface Reflection {
  day?: string;
  mood: number | null;
  energy: number | null;
  best_part: string | null;
  hardest: string | null;
  did: string | null;
  learned: string | null;
  tomorrow: string | null;
}

export interface RestoreResult {
  added: Record<string, number>;
  skipped: Record<string, number>;
}

export interface WeeklyReview {
  week_start?: string;
  went_well: string | null;
  broke_down: string | null;
  adjustment: string | null;
}

export interface JournalEntry extends Reflection {
  day: string;
}

export interface PlaybackItem {
  kind: "block" | "firefly";
  title: string;
  caption: string | null;
  start_min: number | null;
  media_id: string;
  content_type: string;
}

export interface Playback {
  day: string;
  items: PlaybackItem[];
  summary: {
    score: number;
    rings: { body: number; mind: number; life: number };
    done: number;
    planned: number;
    water_quarters: number;
    water_goal_quarters: number;
  };
  reflection: Reflection | null;
}

export interface ProgressDay {
  day: string;
  score: number;
  done: number;
  planned: number;
  photos: number;
  water_quarters: number;
}

export interface Progress {
  days: ProgressDay[];
  streak: number;
  average_7: number | null;
  average_30: number | null;
  photos_30: number;
  water_goal_quarters: number;
}

export interface Settings {
  bottles: number;
  timezone: string;
  wake_min: number;
  bed_min: number;
  block_reminders: boolean;
  water_reminders: boolean;
  planning_reminder: boolean;
  planning_min: number;
  lead_min: number;
  ambient_fireflies: boolean;
  rough_day_offer: boolean;
  vacation_until: string | null;
}

export interface Capture {
  id: string;
  text: string;
  created_at: string;
}

export interface TimerInfo {
  id: string;
  kind: "nap" | "shower" | "scroll";
  minutes: number;
  started_at: string;
  ends_at: string;
}
