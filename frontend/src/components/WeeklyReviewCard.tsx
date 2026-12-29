import { useEffect, useState } from "react";
import { api } from "../services/api";
import type { WeeklyReview } from "../types/api";

const FIELDS = [
  ["went_well", "What went well"],
  ["broke_down", "What broke down"],
  ["adjustment", "One adjustment for next week"],
] as const;

/** Three short notes about the week that just went by. */
export function WeeklyReviewCard({ week }: { week: string }) {
  const [values, setValues] = useState<WeeklyReview>({
    went_well: "",
    broke_down: "",
    adjustment: "",
  });
  const [status, setStatus] = useState("");

  useEffect(() => {
    api.review(week).then(
      (saved) =>
        setValues({
          went_well: saved?.went_well ?? "",
          broke_down: saved?.broke_down ?? "",
          adjustment: saved?.adjustment ?? "",
        }),
      () => undefined,
    );
  }, [week]);

  async function save() {
    setStatus("Saving…");
    try {
      await api.saveReview(week, values);
      setStatus("Saved");
    } catch (e) {
      setStatus(e instanceof Error ? e.message : "Couldn't save");
    }
  }

  return (
    <div className="card stack">
      <h3 className="section-title">Weekly review</h3>
      {FIELDS.map(([key, label]) => (
        <label key={key}>
          {label}
          <textarea
            rows={2}
            value={values[key] ?? ""}
            onChange={(e) => setValues({ ...values, [key]: e.target.value })}
          />
        </label>
      ))}
      <div className="row-buttons">
        <button onClick={save}>Save review</button>
        <span className="muted small" role="status">
          {status}
        </span>
      </div>
    </div>
  );
}
