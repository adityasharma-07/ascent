import { useState } from "react";
import { api } from "../services/api";
import type { Block } from "../types/api";
import {
  EMPTY_STATUS,
  MEDICAL_LINE,
  RED_FLAGS,
  isRedFlag,
  protocolSteps,
  type RecoverStatus,
  type Step,
} from "../utils/recover";
import { Sheet } from "./Sheet";

type Phase = "status" | "redFlag" | "steps" | "done";

const QUESTIONS: [keyof Omit<RecoverStatus, "symptoms">, string][] = [
  ["eaten", "Eaten today?"],
  ["water", "Had water?"],
  ["shower", "Showered?"],
  ["outside", "Been outside?"],
  ["nearPeople", "Been near people?"],
  ["moodIsDriver", "Is this mostly a mood thing?"],
];

/** A quick read of how the day is going, then a short reset. A day counts as
 *  recovered once something is finished after this. */
export function RecoverSheet({
  day,
  blocks,
  onClose,
  onChange,
}: {
  day: string;
  blocks: Block[];
  onClose: () => void;
  onChange: () => void;
}) {
  const [phase, setPhase] = useState<Phase>("status");
  const [status, setStatus] = useState<RecoverStatus>(EMPTY_STATUS);
  const [steps, setSteps] = useState<Step[]>([]);
  const [checked, setChecked] = useState<Set<number>>(new Set());

  async function begin() {
    if (isRedFlag(status)) return setPhase("redFlag");
    // Drop the "if time allows" blocks so the rest of the day asks for less.
    await Promise.all(
      blocks.filter((b) => b.is_optional && b.state === "planned").map((b) => api.skipBlock(b.id)),
    );
    setSteps(protocolSteps(status));
    setPhase("steps");
    onChange();
  }

  async function finish() {
    await api.finishRecovery(day, checked.size);
    setPhase("done");
    onChange();
  }

  const toggle = (i: number) =>
    setChecked((set) => {
      const next = new Set(set);
      if (!next.delete(i)) next.add(i);
      return next;
    });

  return (
    <Sheet title="Recover the day" onClose={onClose}>
      {phase === "status" && (
        <div className="stack">
          <p className="muted">
            One bad decision doesn't narrate the rest of the day. A quick read, then a reset.
          </p>
          {QUESTIONS.map(([key, label]) => (
            <label className="setting" key={key}>
              {label}
              <input
                type="checkbox"
                role="switch"
                checked={status[key]}
                onChange={(e) => setStatus({ ...status, [key]: e.target.checked })}
              />
            </label>
          ))}
          <div className="eyebrow">Feeling any of these?</div>
          {RED_FLAGS.map((symptom) => (
            <label className="setting" key={symptom}>
              {symptom}
              <input
                type="checkbox"
                role="switch"
                checked={status.symptoms.includes(symptom)}
                onChange={(e) =>
                  setStatus({
                    ...status,
                    symptoms: e.target.checked
                      ? [...status.symptoms, symptom]
                      : status.symptoms.filter((s) => s !== symptom),
                  })
                }
              />
            </label>
          ))}
          <button className="primary" onClick={begin}>
            Build my reset
          </button>
        </div>
      )}
      {phase === "redFlag" && (
        <div className="stack">
          <h3>This needs care, not a plan.</h3>
          <p>{MEDICAL_LINE}</p>
          <p className="muted small">Ascent will be here when you're taken care of.</p>
          <button onClick={onClose}>Close</button>
        </div>
      )}
      {phase === "steps" && (
        <div className="stack">
          <p className="muted">The next hour or two. One at a time.</p>
          {steps.map((step, i) => (
            <button
              key={step.title}
              className={`step ${checked.has(i) ? "checked" : ""}`}
              onClick={() => toggle(i)}
            >
              <span className="step-mark">{checked.has(i) ? "✓" : ""}</span>
              <span>
                <strong>{step.title}</strong>
                <span className="muted small step-detail">{step.detail}</span>
              </span>
            </button>
          ))}
          <button className="primary" onClick={finish}>
            {checked.size >= steps.length ? "Done, this counts" : "I've done what I can"}
          </button>
        </div>
      )}
      {phase === "done" && (
        <div className="stack">
          <h3>Reset done.</h3>
          <p className="muted">
            Next point: pick up the first thing on your timeline. Anything you finish from here
            turns the day around.
          </p>
          <button className="primary" onClick={onClose}>
            Back to today
          </button>
        </div>
      )}
    </Sheet>
  );
}
