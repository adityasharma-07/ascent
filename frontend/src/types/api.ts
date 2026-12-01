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
  created_at: string;
  photo_ids: string[];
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
