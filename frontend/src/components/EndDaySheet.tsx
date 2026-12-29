import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../services/api";
import type { Reflection } from "../types/api";
import { ReflectionForm } from "./ReflectionForm";
import { Sheet } from "./Sheet";

/** The five short questions, then where to go next. */
export function EndDaySheet({
  day,
  onClose,
  onPlanTomorrow,
  onPlayback,
}: {
  day: string;
  onClose: () => void;
  onPlanTomorrow: () => void;
  onPlayback: () => void;
}) {
  const navigate = useNavigate();
  const [saved, setSaved] = useState<Reflection | null | undefined>(undefined);
  const [done, setDone] = useState(false);

  useEffect(() => {
    api.reflection(day).then(setSaved, () => setSaved(null));
  }, [day]);

  return (
    <Sheet title="End the day" onClose={onClose}>
      {saved !== undefined && (
        <ReflectionForm day={day} saved={saved} onSaved={() => setDone(true)} />
      )}
      {done && (
        <div className="sheet-actions">
          <button onClick={onPlanTomorrow}>Plan tomorrow</button>
          <button onClick={() => navigate("/fireflies")}>Make today's firefly</button>
          <button onClick={onPlayback}>Look back at today</button>
        </div>
      )}
    </Sheet>
  );
}
