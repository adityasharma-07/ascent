import { useEffect, useState } from "react";
import { DayPlayback } from "../components/DayPlayback";
import { Heatmap } from "../components/Heatmap";
import { Journal } from "../components/Journal";
import { ScoreChart } from "../components/ScoreChart";
import { WeeklyReviewCard } from "../components/WeeklyReviewCard";
import { api } from "../services/api";
import type { Progress } from "../types/api";
import { planDay } from "../utils/time";

function Stat({ value, label }: { value: string; label: string }) {
  return (
    <div className="stat">
      <div className="stat-value num">{value}</div>
      <div className="muted small">{label}</div>
    </div>
  );
}

export function ProgressPage() {
  const [progress, setProgress] = useState<Progress | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [playing, setPlaying] = useState<string | null>(null);

  useEffect(() => {
    api.progress(planDay()).then(setProgress, (e: Error) => setError(e.message));
  }, []);

  if (error) return <p className="error">{error}</p>;
  if (!progress) return null;

  const week = progress.days.slice(-7);
  const waterAverage = week.reduce((sum, d) => sum + d.water_quarters, 0) / 7 / 4;

  return (
    <section className="progress stack-lg">
      <h2 className="page-title">Progress</h2>
      <div className="card stats">
        <Stat value={`${progress.streak}`} label="day streak" />
        <Stat
          value={progress.average_7 === null ? "–" : `${progress.average_7}`}
          label="7-day average"
        />
        <Stat
          value={progress.average_30 === null ? "–" : `${progress.average_30}`}
          label="30-day average"
        />
        <Stat value={`${progress.photos_30}`} label="photos in 30 days" />
      </div>

      <div className="card">
        <h3 className="section-title">Daily score, last 30 days</h3>
        <ScoreChart days={progress.days} />
      </div>

      <div className="card">
        <h3 className="section-title">Heatmap</h3>
        <Heatmap days={progress.days} onOpen={setPlaying} />
        <p className="muted small">Tap a day to look back at it.</p>
      </div>

      <div className="card">
        <h3 className="section-title">This week</h3>
        <ul className="week">
          {week.map((d) => (
            <li key={d.day}>
              <span className="num">{d.day.slice(5)}</span>
              <span>{d.planned ? `${d.done}/${d.planned} done` : "nothing planned"}</span>
              <span className="num muted">{d.planned ? d.score : ""}</span>
            </li>
          ))}
        </ul>
        <p className="muted small">
          Water this week: <span className="num">{waterAverage.toFixed(1)}</span> of{" "}
          {progress.water_goal_quarters / 4} bottles a day on average.
        </p>
      </div>
      <WeeklyReviewCard week={planDay()} />
      <Journal />
      {playing && <DayPlayback day={playing} onClose={() => setPlaying(null)} />}
    </section>
  );
}
