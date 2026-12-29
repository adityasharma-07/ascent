import { useCallback, useEffect, useRef, useState } from "react";
import { AddBlockForm } from "../components/AddBlockForm";
import { BlockRow } from "../components/BlockRow";
import { DayPlayback } from "../components/DayPlayback";
import { PlanWithAI } from "../components/PlanWithAI";
import { PlusIcon } from "../components/icons";
import { Sheet } from "../components/Sheet";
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
  const [sheet, setSheet] = useState<"add" | null>(null);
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

  const heading = new Date(`${day}T12:00:00`).toLocaleDateString(undefined, {
    weekday: "long",
    month: "long",
    day: "numeric",
  });

  return (
    <>
      <nav className="day-nav">
        <button
          className="icon-button"
          onClick={() => setDay(shiftDay(day, -1))}
          aria-label="Previous day"
        >
          ‹
        </button>
        <div className="day-title">
          <strong>{heading}</strong>
          {!isToday && (
            <button className="link small" onClick={() => setDay(planDay())}>
              Back to today
            </button>
          )}
        </div>
        <button
          className="icon-button"
          onClick={() => setDay(shiftDay(day, 1))}
          aria-label="Next day"
        >
          ›
        </button>
      </nav>

      {error && <p className="error">{error}</p>}
      {notice && <p className="notice small">{notice}</p>}

      {summary && (
        <>
          <section className="card hero">
            <Rings score={summary.score} rings={summary.rings} />
            {isToday && (
              <div className="now-next">
                <div>
                  <div className="eyebrow">Now</div>
                  <div className="now-title">{now ? now.title : "Nothing scheduled"}</div>
                </div>
                {next && (
                  <div>
                    <div className="eyebrow">Next</div>
                    <div>
                      {next.title}{" "}
                      <span className="muted small num">
                        {rangeLabel(next.start_min, next.end_min)}
                      </span>
                    </div>
                  </div>
                )}
              </div>
            )}
          </section>

          <section className="card">
            <WaterBottles
              quarters={summary.water_quarters}
              goalQuarters={summary.water_goal_quarters}
              onAdd={() => water("log")}
              onUndo={() => water("undo")}
            />
          </section>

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

          {playing && <DayPlayback day={day} onClose={() => setPlaying(false)} />}

          {planner && (
            <PlanWithAI
              welcome={planner === "welcome"}
              onImport={importCsv}
              onClose={closePlanner}
            />
          )}

          <div className="plan-head">
            <h2>Plan</h2>
            <button onClick={() => setSheet("add")}>
              <PlusIcon /> Add
            </button>
          </div>

          {summary.blocks.length === 0 ? (
            <div className="card empty">
              <p>Nothing planned for this day.</p>
              <div className="row-buttons">
                <button className="primary" onClick={() => setPlanner("plan")}>
                  Plan it with your assistant
                </button>
                <button onClick={() => setSheet("add")}>Add a block</button>
              </div>
            </div>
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

          {sheet && (
            <Sheet title="Add to this day" onClose={() => setSheet(null)}>
              <div className="sheet-actions">
                <button
                  onClick={() => {
                    setSheet(null);
                    setPlanner("plan");
                  }}
                >
                  Plan with your assistant
                </button>
                <button
                  onClick={() => {
                    setSheet(null);
                    csvInput.current?.click();
                  }}
                >
                  Import a CSV
                </button>
                <button
                  onClick={() => {
                    setSheet(null);
                    setPlaying(true);
                  }}
                >
                  Play back the day
                </button>
              </div>
              <AddBlockForm
                day={day}
                onAdded={() => {
                  setSheet(null);
                  reload();
                }}
              />
            </Sheet>
          )}
        </>
      )}
    </>
  );
}
