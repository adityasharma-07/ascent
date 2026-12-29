// All backend calls go through this module so error handling lives in one place.
import type {
  ApiToken,
  Block,
  DaySummary,
  Firefly,
  ImportResult,
  NewApiToken,
  NewBlock,
  Playback,
  JournalEntry,
  Progress,
  RestoreResult,
  WeeklyReview,
  Capture,
  Reflection,
  Settings,
  TimerInfo,
  User,
} from "../types/api";

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/+$/, "");

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const isForm = init.body instanceof FormData;
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      credentials: "include",
      headers: isForm ? init.headers : { "Content-Type": "application/json", ...init.headers },
    });
  } catch {
    throw new ApiError(0, "Can't reach the server. Is the backend running?");
  }
  if (!response.ok) {
    let message = response.statusText;
    try {
      const body = await response.json();
      if (typeof body.detail === "string") message = body.detail;
      else if (Array.isArray(body.detail)) message = body.detail[0]?.msg ?? message;
    } catch {
      // Non-JSON error body: keep the status text.
    }
    throw new ApiError(response.status, message);
  }
  return response.status === 204 ? (undefined as T) : ((await response.json()) as T);
}

const json = (body: unknown) => JSON.stringify(body);

export interface FireflyFilters {
  favorites?: boolean;
  archived?: boolean;
  q?: string;
  year?: number;
  month?: number;
}

export const api = {
  me: () => request<User>("/api/auth/me"),
  login: (email: string, password: string) =>
    request<User>("/api/auth/login", { method: "POST", body: json({ email, password }) }),
  register: (email: string, display_name: string, password: string) =>
    request<User>("/api/auth/register", {
      method: "POST",
      body: json({ email, display_name, password }),
    }),
  logout: () => request<void>("/api/auth/logout", { method: "POST" }),

  day: (day: string) => request<DaySummary>(`/api/days/${day}`),
  logWater: (day: string) => request<DaySummary>(`/api/days/${day}/water`, { method: "POST" }),
  undoWater: (day: string) =>
    request<DaySummary>(`/api/days/${day}/water/last`, { method: "DELETE" }),

  restoreArchive: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<RestoreResult>("/api/archive/restore", { method: "POST", body: form });
  },
  review: (week: string) => request<WeeklyReview | null>(`/api/progress/review/${week}`),
  saveReview: (week: string, body: WeeklyReview) =>
    request<WeeklyReview>(`/api/progress/review/${week}`, { method: "PUT", body: json(body) }),
  journal: (q = "") =>
    request<JournalEntry[]>(`/api/progress/journal?${new URLSearchParams({ q })}`),
  progress: (end: string) => request<Progress>(`/api/progress?end=${end}`),
  playback: (day: string) => request<Playback>(`/api/days/${day}/playback`),
  reflection: (day: string) => request<Reflection | null>(`/api/days/${day}/reflection`),
  saveReflection: (day: string, reflection: Reflection) =>
    request<Reflection>(`/api/days/${day}/reflection`, { method: "PUT", body: json(reflection) }),

  createBlock: (block: NewBlock) =>
    request<Block>("/api/blocks", { method: "POST", body: json(block) }),
  updateBlock: (id: string, changes: Partial<Block> & { remember_photo_choice?: boolean }) =>
    request<Block>(`/api/blocks/${id}`, { method: "PATCH", body: json(changes) }),
  deleteBlock: (id: string) => request<void>(`/api/blocks/${id}`, { method: "DELETE" }),
  completeBlock: (id: string, photo?: Blob) => {
    const form = new FormData();
    if (photo) form.append("photo", photo, "proof.jpg");
    return request<Block>(`/api/blocks/${id}/complete`, { method: "POST", body: form });
  },
  uncompleteBlock: (id: string) =>
    request<Block>(`/api/blocks/${id}/uncomplete`, { method: "POST" }),
  skipBlock: (id: string) => request<Block>(`/api/blocks/${id}/skip`, { method: "POST" }),
  importCsv: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<ImportResult>("/api/blocks/import", { method: "POST", body: form });
  },

  fireflies: (filters: FireflyFilters = {}) => {
    const query = new URLSearchParams();
    if (filters.favorites) query.set("favorites", "true");
    if (filters.archived) query.set("archived", "true");
    if (filters.q) query.set("q", filters.q);
    if (filters.year) query.set("year", String(filters.year));
    if (filters.month) query.set("month", String(filters.month));
    return request<Firefly[]>(`/api/fireflies?${query}`);
  },
  onThisDay: (day: string) => request<Firefly[]>(`/api/fireflies/on-this-day?day=${day}`),
  /** Resolves to undefined when there is no offer today (204). */
  roughDay: (day: string) => request<Firefly | undefined>(`/api/fireflies/rough-day?day=${day}`),
  createFirefly: (day: string, title: string, caption: string, photos: Blob[]) => {
    const form = new FormData();
    form.append("day", day);
    form.append("title", title);
    if (caption) form.append("caption", caption);
    photos.forEach((file) =>
      form.append("photos", file, file.type.startsWith("video/") ? "clip" : "photo.jpg"),
    );
    return request<Firefly>("/api/fireflies", { method: "POST", body: form });
  },
  updateFirefly: (
    id: string,
    changes: Partial<Pick<Firefly, "title" | "caption" | "is_favorite" | "is_archived">>,
  ) => request<Firefly>(`/api/fireflies/${id}`, { method: "PATCH", body: json(changes) }),
  deleteFirefly: (id: string) => request<void>(`/api/fireflies/${id}`, { method: "DELETE" }),
  /** Resolves to undefined when the jar is empty (204). */
  pullFromJar: (recent: string[]) => {
    const query = new URLSearchParams(recent.map((id) => ["recent", id]));
    return request<Firefly | undefined>(`/api/fireflies/jar?${query}`);
  },

  tokens: () => request<ApiToken[]>("/api/tokens"),
  createToken: (name: string) =>
    request<NewApiToken>("/api/tokens", { method: "POST", body: json({ name }) }),
  revokeToken: (id: string) => request<void>(`/api/tokens/${id}`, { method: "DELETE" }),

  captures: () => request<Capture[]>("/api/captures"),
  addCapture: (text: string) =>
    request<Capture>("/api/captures", { method: "POST", body: json({ text }) }),
  deleteCapture: (id: string) => request<void>(`/api/captures/${id}`, { method: "DELETE" }),
  timers: () => request<TimerInfo[]>("/api/timers"),
  startTimer: (kind: TimerInfo["kind"], minutes: number) =>
    request<TimerInfo>("/api/timers", { method: "POST", body: json({ kind, minutes }) }),
  dismissTimer: (id: string) => request<void>(`/api/timers/${id}`, { method: "DELETE" }),
  finishRecovery: (day: string, stepsDone: number) =>
    request<void>(`/api/days/${day}/recover`, {
      method: "POST",
      body: json({ steps_done: stepsDone }),
    }),
  shiftDay: (day: string, minutes: number, fromMin: number) =>
    request<{ moved: number }>(`/api/days/${day}/shift`, {
      method: "POST",
      body: json({ minutes, from_min: fromMin }),
    }),
  settings: () => request<Settings>("/api/settings"),
  saveSettings: (settings: Settings) =>
    request<Settings>("/api/settings", { method: "PUT", body: json(settings) }),
  pushKey: () => request<{ public_key: string }>("/api/push/key"),
  pushSubscribe: (subscription: PushSubscriptionJSON) =>
    request<void>("/api/push/subscribe", { method: "POST", body: json(subscription) }),
  pushUnsubscribe: (endpoint: string) =>
    request<void>("/api/push/unsubscribe", { method: "POST", body: json({ endpoint }) }),
  pushTest: () => request<{ sent: number }>("/api/push/test", { method: "POST" }),

  archiveUrl: () => `${API_BASE_URL}/api/archive`,
  photoUrl: (photoId: string) => `${API_BASE_URL}/api/photos/${photoId}`,
};
