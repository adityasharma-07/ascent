import { useEffect, useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { ArchiveSection } from "../components/ArchiveSection";
import { api } from "../services/api";
import type { Settings, User } from "../types/api";
import { disablePush, enablePush, pushState, type PushState } from "../utils/push";
import { parseClock, toClockInput } from "../utils/time";

function Switch({
  label,
  hint,
  checked,
  onChange,
}: {
  label: string;
  hint?: string;
  checked: boolean;
  onChange: (value: boolean) => void;
}) {
  return (
    <label className="setting">
      <span>
        {label}
        {hint && <span className="muted small hint">{hint}</span>}
      </span>
      <input
        type="checkbox"
        role="switch"
        checked={checked}
        onChange={(e) => onChange(e.target.checked)}
      />
    </label>
  );
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="card stack">
      <h3 className="section-title">{title}</h3>
      {children}
    </section>
  );
}

function TimeField({
  label,
  minutes,
  onChange,
}: {
  label: string;
  minutes: number;
  onChange: (minutes: number) => void;
}) {
  return (
    <label className="setting">
      {label}
      <input
        type="time"
        value={toClockInput(minutes)}
        onChange={(e) => {
          const value = parseClock(e.target.value);
          if (value !== null) onChange(value);
        }}
      />
    </label>
  );
}

export function SettingsPage({
  user,
  settings,
  onSettings,
  onLogout,
}: {
  user: User;
  settings: Settings | null;
  onSettings: (settings: Settings) => void;
  onLogout: () => void;
}) {
  const [push, setPush] = useState<PushState>("off");
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    pushState().then(setPush);
  }, []);

  if (!settings) return null;

  async function save(changes: Partial<Settings>) {
    const next = { ...settings!, ...changes };
    onSettings(next);
    try {
      await api.saveSettings(next);
      setMessage(null);
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "Couldn't save");
    }
  }

  async function togglePush() {
    setMessage(null);
    try {
      if (push === "on") {
        await disablePush();
      } else {
        // The server needs the timezone before it can time anything.
        await save({});
        await enablePush();
      }
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "Couldn't change notifications");
    }
    setPush(await pushState());
  }

  async function sendTest() {
    try {
      await api.pushTest();
      setMessage("Sent. It should arrive in a moment.");
    } catch (e) {
      setMessage(e instanceof Error ? e.message : "Couldn't send");
    }
  }

  return (
    <section className="stack-lg">
      <h2 className="page-title">Settings</h2>
      {message && <p className="notice small">{message}</p>}

      <Section title="Notifications">
        {push === "unsupported" && (
          <p className="muted small">
            This browser can't show notifications. On an iPhone, add Ascent to the Home Screen first
            (Share, then Add to Home Screen) and open it from there.
          </p>
        )}
        {push === "denied" && (
          <p className="muted small">
            Notifications are blocked. Allow them for Ascent in your device settings, then come
            back.
          </p>
        )}
        {(push === "on" || push === "off") && (
          <div className="row-buttons">
            <button className={push === "off" ? "primary" : ""} onClick={togglePush}>
              {push === "on" ? "Turn off on this device" : "Turn on for this device"}
            </button>
            {push === "on" && <button onClick={sendTest}>Send a test</button>}
          </div>
        )}
        <Switch
          label="Block reminders"
          checked={settings.block_reminders}
          onChange={(v) => save({ block_reminders: v })}
        />
        <label className="setting">
          Remind me before a block
          <select
            value={settings.lead_min}
            onChange={(e) => save({ lead_min: Number(e.target.value) })}
          >
            {[0, 5, 10, 15, 30].map((m) => (
              <option key={m} value={m}>
                {m === 0 ? "At the start" : `${m} minutes`}
              </option>
            ))}
          </select>
        </label>
        <Switch
          label="Water reminders"
          hint="Only when you're behind"
          checked={settings.water_reminders}
          onChange={(v) => save({ water_reminders: v })}
        />
        <Switch
          label="Nightly planning reminder"
          hint="Only if tomorrow is empty"
          checked={settings.planning_reminder}
          onChange={(v) => save({ planning_reminder: v })}
        />
        {settings.planning_reminder && (
          <TimeField
            label="Planning reminder time"
            minutes={settings.planning_min}
            onChange={(v) => save({ planning_min: v })}
          />
        )}
      </Section>

      <Section title="Day">
        <TimeField
          label="Usual wake time"
          minutes={settings.wake_min}
          onChange={(v) => save({ wake_min: v })}
        />
        <TimeField
          label="Usual bedtime"
          minutes={settings.bed_min}
          onChange={(v) => save({ bed_min: v })}
        />
        <label className="setting">
          <span>
            Vacation until
            <span className="muted small hint">No reminders until this date</span>
          </span>
          <input
            type="date"
            value={settings.vacation_until ?? ""}
            onChange={(e) => save({ vacation_until: e.target.value || null })}
          />
        </label>
      </Section>

      <Section title="Water">
        <label className="setting">
          Bottles a day
          <select
            value={settings.bottles}
            onChange={(e) => save({ bottles: Number(e.target.value) })}
          >
            {[1, 2, 3, 4, 5, 6, 7, 8].map((n) => (
              <option key={n}>{n}</option>
            ))}
          </select>
        </label>
      </Section>

      <Section title="Look">
        <Switch
          label="Drifting fireflies"
          hint="Turn off to keep the background still"
          checked={settings.ambient_fireflies}
          onChange={(v) => save({ ambient_fireflies: v })}
        />
        <Switch
          label="Offer a firefly on rough days"
          hint="Shows a memory on Today after a low-scoring day"
          checked={settings.rough_day_offer}
          onChange={(v) => save({ rough_day_offer: v })}
        />
      </Section>

      <ArchiveSection />

      <Link className="card row-link" to="/connect">
        <div>
          <strong>Connect an AI assistant</strong>
          <div className="muted small">Let your assistant read and plan your days.</div>
        </div>
        <span aria-hidden="true">›</span>
      </Link>

      <section className="card stack">
        <div>
          <div className="eyebrow">Signed in as</div>
          <div>{user.display_name}</div>
          <div className="muted small">{user.email}</div>
        </div>
        <button onClick={onLogout}>Log out</button>
      </section>
    </section>
  );
}
