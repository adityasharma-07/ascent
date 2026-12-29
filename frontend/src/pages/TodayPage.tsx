import { useCallback, useEffect, useRef, useState } from "react";
import { AddBlockForm } from "../components/AddBlockForm";
import { BlockRow } from "../components/BlockRow";
import { CaptureSheet } from "../components/CaptureSheet";
import { DayPlayback } from "../components/DayPlayback";
import { EndDaySheet } from "../components/EndDaySheet";
import { FireflyCard } from "../components/FireflyCard";
import { PlanWithAI } from "../components/PlanWithAI";
import { RecoverSheet } from "../components/RecoverSheet";
import { PlusIcon } from "../components/icons";
import { Rings } from "../components/Rings";
import { Sheet } from "../components/Sheet";
import { TimerBanner } from "../components/TimerBanner";
import { TimerSheet } from "../components/TimerSheet";
import { WakeFlow } from "../components/WakeFlow";
import { WaterBottles } from "../components/WaterBottles";
import { api } from "../services/api";
import { useSettings } from "../settingsContext";
import type { DaySummary, Firefly, TimerInfo } from "../types/api";
import { nowAndNext } from "../utils/nowNext";
import { minutesIntoPlanDay, planDay, rangeLabel, shiftDay } from "../utils/time";

const WELCOMED_KEY = "ascent.welcomed";

type Sheets =
  | { kind: "add"; title?: string }
  | { kind: "tools" }
  | { kind: "recover" }
  | { kind: "capture" }
  | { kind: "endday" }
  | { kind: "wake" }
  | { kind: "timer"; timer: TimerInfo["kind"] };

export function TodayPage() {
  const settings = useSettings();
  const [day, setDay] = useState(planDay());
  const [summary, setSummary] = useState<DaySummary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const csvInput = useRef<HTMLInputElement>(null);
  const [playing, setPlaying] = useState(false);
  const [sheet, setSheet] = useState<Sheets | null>(null);
  const [timerKey, setTimerKey] = useState(0);
  const [offer, setOffer] = useState<Firefly | null>(null);
  const [wakeDone, setWakeDone] = useState(
    () => !!localStorage.getItem(`ascent.wake.${planDay()}`),
  );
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
    setWakeDone(!!localStorage.getItem(`ascent.wake.${day}`));
  }, [day]);

  useEffect(reload, [reload]);

  // After a low-scoring day, one memory stays on Today until it's dismissed.
  useEffect(() => {
    setOffer(null);
    if (day !== planDay() || settings?.rough_day_offer === false) return;
    if (localStorage.getItem(`ascent.rough.${day}`)) return;
    api.roughDay(day).then(
      (f) => setOffer(f ?? null),
      () => undefined,
    );
  }, [day, settings?.rough_day_offer]);

  const isToday = day === planDay();
  const hour = new Date().getHours();
  const { now, next } = summary && isToday ? nowAndNext(summary.blocks, minutesIntoPlanDay()) : {};
  const showWake = isToday && hour >= 4 && hour < 13 && !wakeDone;
  const windingDown = isToday && (hour >= 20 || hour < 4);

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

  const close = () => setSheet(null);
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
          {isToday && <TimerBanner refreshKey={timerKey} />}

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
            {summary.recovered && <p className="recovered small">You turned this day around.</p>}
          </section>

          {offer && (
            <section className="card stack">
              <div className="eyebrow">A memory for today</div>
              <FireflyCard firefly={offer} onChange={setOffer} />
              <button
                className="link small"
                onClick={() => {
                  localStorage.setItem(`ascent.rough.${day}`, "1");
                  setOffer(null);
                }}
              >
                Not now
              </button>
            </section>
          )}

          {showWake && (
            <section className="card stack wake-card">
              <h2 className="card-title">You're up.</h2>
              <p className="muted small">Morning starts the night before, but today starts now.</p>
              <button className="primary" onClick={() => setSheet({ kind: "wake" })}>
                Start the wake flow
              </button>
            </section>
          )}

          {windingDown && (
            <section className="card stack">
              <h2 className="card-title">Winding down</h2>
              <div className="row-buttons">
                <button className="primary" onClick={() => setSheet({ kind: "endday" })}>
                  End the day
                </button>
                <button onClick={() => setPlaying(true)}>See your day</button>
              </div>
            </section>
          )}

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
            <span className="row-buttons">
              <button onClick={() => setSheet({ kind: "tools" })}>Tools</button>
              <button onClick={() => setSheet({ kind: "add" })}>
                <PlusIcon /> Add
              </button>
            </span>
          </div>

          {summary.blocks.length === 0 ? (
            <div className="card empty">
              <p>Nothing planned for this day.</p>
              <div className="row-buttons">
                <button className="primary" onClick={() => setPlanner("plan")}>
                  Plan it with your assistant
                </button>
                <button onClick={() => setSheet({ kind: "add" })}>Add a block</button>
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

          {sheet?.kind === "add" && (
            <Sheet title="Add to this day" onClose={close}>
              <div className="sheet-actions">
                <button
                  onClick={() => {
                    close();
                    setPlanner("plan");
                  }}
                >
                  Plan with your assistant
                </button>
                <button
                  onClick={() => {
                    close();
                    csvInput.current?.click();
                  }}
                >
                  Import a CSV
                </button>
              </div>
              <AddBlockForm
                day={day}
                initialTitle={sheet.title}
                onAdded={() => {
                  close();
                  reload();
                }}
              />
            </Sheet>
          )}

          {sheet?.kind === "tools" && (
            <Sheet title="Tools" onClose={close}>
              <div className="sheet-actions">
                <button onClick={() => setSheet({ kind: "recover" })}>Recover the day</button>
                <button onClick={() => setSheet({ kind: "timer", timer: "shower" })}>Shower</button>
                <button onClick={() => setSheet({ kind: "timer", timer: "scroll" })}>
                  Scroll on purpose
                </button>
                <button onClick={() => setSheet({ kind: "timer", timer: "nap" })}>Nap</button>
                <button onClick={() => setSheet({ kind: "capture" })}>Inbox</button>
                <button
                  onClick={() => {
                    close();
                    setPlaying(true);
                  }}
                >
                  See your day
                </button>
                <button onClick={() => setSheet({ kind: "endday" })}>End the day</button>
              </div>
            </Sheet>
          )}

          {sheet?.kind === "recover" && (
            <RecoverSheet day={day} blocks={summary.blocks} onClose={close} onChange={reload} />
          )}
          {sheet?.kind === "timer" && (
            <TimerSheet
              kind={sheet.timer}
              onClose={close}
              onStarted={() => setTimerKey((k) => k + 1)}
            />
          )}
          {sheet?.kind === "capture" && (
            <CaptureSheet
              onClose={close}
              onAddBlock={(title) => setSheet({ kind: "add", title })}
            />
          )}
          {sheet?.kind === "endday" && (
            <EndDaySheet
              day={day}
              onClose={close}
              onPlanTomorrow={() => {
                close();
                setDay(shiftDay(day, 1));
                setPlanner("plan");
              }}
              onPlayback={() => {
                close();
                setPlaying(true);
              }}
            />
          )}
          {sheet?.kind === "wake" && (
            <WakeFlow
              day={day}
              blocks={summary.blocks}
              wakeMin={settings?.wake_min ?? 450}
              onClose={close}
              onChange={reload}
            />
          )}
        </>
      )}
    </>
  );
}
