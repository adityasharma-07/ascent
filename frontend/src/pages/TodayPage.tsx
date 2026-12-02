import { useCallback, useEffect, useRef, useState } from "react";
import { AddBlockForm } from "../components/AddBlockForm";
import { BlockRow } from "../components/BlockRow";
import { DayPlayback } from "../components/DayPlayback";
import { PlanWithAI } from "../components/PlanWithAI";
import { Rings } from "../components/Rings";
import { WaterBottles } from "../components/WaterBottles";
import { api } from "../services/api";
import type { DaySummary } from "../types/api";
import { nowAndNext } from "../utils/nowNext";
import { minutesIntoPlanDay, planDay, rangeLabel, shiftDay } from "../utils/time";

const WELCOMED_KEY = "ascent.welcomed";

export function TodayPage() {
  const [day, setDay] = useState(planDay());
  const [summary, setSummary] = useState<DaySummary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const csvInput = useRef<HTMLInputElement>(null);
  const [playing, setPlaying] = useState(false);
  // First visit on this device opens the welcome; afterwards the toolbar button does.
  const [planner, setPlanner] = useState<"welcome" | "plan" | null>(() =>
    localStorage.getItem(WELCOMED_KEY) ? null : "welcome",
  );

  function closePlanner() {
    localStorage.setItem(WELCOMED_KEY, "1");
    setPlanner(null);
  }

  const reload = useCallback(() => {
    api.day(day).then(
      (s) => {
        setSummary(s);
        setError(null);
      },
      (e: Error) => setError(e.message),
    );
  }, [day]);

  useEffect(reload, [reload]);

  const isToday = day === planDay();
  const { now, next } = summary && isToday ? nowAndNext(summary.blocks, minutesIntoPlanDay()) : {};

  async function importCsv(file: File) {
    try {
      const result = await api.importCsv(file);
      const skipped = result.warnings.filter((w) => w.row_skipped).length;
      setNotice(
        `Imported ${result.imported} block${result.imported === 1 ? "" : "s"}` +
          (result.warnings.length
            ? ` · ${result.warnings.length} warning(s), ${skipped} skipped`
            : ""),
      );
      if (result.days[0]) setDay(result.days[0]);
      reload();
    } catch (e) {
      setNotice(e instanceof Error ? e.message : "Import failed");
    }
  }

  async function water(action: "log" | "undo") {
    setSummary(await (action === "log" ? api.logWater(day) : api.undoWater(day)));
  }

  return (
    <>
      <nav className="day-nav">
        <button
          className="link"
          onClick={() => setDay(shiftDay(day, -1))}
          aria-label="Previous day"
        >
          ‹
        </button>
        <strong>{isToday ? "Today" : day}</strong>
        <button className="link" onClick={() => setDay(shiftDay(day, 1))} aria-label="Next day">
          ›
        </button>
      </nav>

      {error && <p className="error">{error}</p>}

      {summary && (
        <>
          <section className="hero">
            <Rings score={summary.score} rings={summary.rings} />
            <div className="stack">
              {isToday && (
                <>
                  <div>
                    <div className="eyebrow">Now</div>
                    <div>{now ? now.title : "Nothing scheduled"}</div>
                  </div>
                  {next && (
                    <div>
                      <div className="eyebrow">Next</div>
                      <div>
                        {next.title}{" "}
                        <span className="muted small">
                          {rangeLabel(next.start_min, next.end_min)}
                        </span>
                      </div>
                    </div>
                  )}
                </>
              )}
              <WaterBottles
                quarters={summary.water_quarters}
                goalQuarters={summary.water_goal_quarters}
                onAdd={() => water("log")}
                onUndo={() => water("undo")}
              />
            </div>
          </section>

          <div className="toolbar">
            <button className="primary" onClick={() => setPlanner("plan")}>
              Plan with AI
            </button>
            <button onClick={() => setPlaying(true)}>Play back the day</button>
            <button onClick={() => csvInput.current?.click()}>Import CSV</button>
            <input
              ref={csvInput}
              type="file"
              accept=".csv,text/csv"
              hidden
              onChange={(e) => {
                const file = e.target.files?.[0];
                e.target.value = "";
                if (file) importCsv(file);
              }}
            />
            {notice && <span className="muted small">{notice}</span>}
          </div>

          {playing && <DayPlayback day={day} onClose={() => setPlaying(false)} />}

          {planner && (
            <PlanWithAI
              welcome={planner === "welcome"}
              onImport={importCsv}
              onClose={closePlanner}
            />
          )}

          <AddBlockForm day={day} onAdded={reload} />

          {summary.blocks.length === 0 ? (
            <p className="muted empty">No blocks yet. Add one or import a CSV.</p>
          ) : (
            <ol className="timeline">
              {summary.blocks.map((block) => (
                <BlockRow
                  key={block.id}
                  block={block}
                  isNow={block.id === now?.id}
                  onChange={reload}
                />
              ))}
            </ol>
          )}
        </>
      )}
    </>
  );
}
