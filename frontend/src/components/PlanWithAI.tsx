import { useEffect, useRef, useState } from "react";

const PROMPT_URL = "/ascent-planner-prompt.md";

export function PlanWithAI({
  welcome,
  onImport,
  onClose,
}: {
  welcome: boolean;
  onImport: (file: File) => Promise<void>;
  onClose: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [prompt, setPrompt] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [pasted, setPasted] = useState("");
  const [status, setStatus] = useState<string | null>(null);

  useEffect(() => {
    dialog.current?.showModal();
    // Fetched up front: Safari only allows clipboard writes directly inside a tap.
    fetch(PROMPT_URL)
      .then((r) => r.text())
      .then(setPrompt, () => setStatus("Couldn't load the prompt. Try Download instead."));
  }, []);

  async function copy() {
    if (!prompt) return;
    try {
      await navigator.clipboard.writeText(prompt);
      setCopied(true);
    } catch {
      setStatus("Your browser blocked copying. Use Download instead.");
    }
  }

  async function importPasted() {
    setStatus(null);
    await onImport(new File([pasted], "plan.csv", { type: "text/csv" }));
    onClose();
  }

  return (
    <dialog ref={dialog} className="plan-dialog" onClose={onClose}>
      {welcome ? (
        <>
          <h2>Welcome to Ascent</h2>
          <p>
            Plan your day as blocks of time, finish each block with a photo, and at night your
            photos show what the day actually looked like. Moments worth keeping become fireflies,
            and the jar brings them back later.
          </p>
          <h3>Plan it with your own AI</h3>
        </>
      ) : (
        <h2>Plan with your AI</h2>
      )}
      <p className="muted">
        Ascent comes with a planning prompt for ChatGPT, Claude, Gemini or any assistant you use.
      </p>
      <ol className="steps">
        <li>Copy the prompt (or download it) and paste it into a new chat.</li>
        <li>Answer its first few questions so it learns your routine and goals.</li>
        <li>Talk through your day. Adjust the plan until it's right, then say "CSV me".</li>
        <li>Paste the CSV it gives you below, or save it and use Import CSV.</li>
      </ol>
      <div className="row-buttons">
        <button className="primary" onClick={copy} disabled={!prompt}>
          {copied ? "Copied" : "Copy prompt"}
        </button>
        <a className="button" href={PROMPT_URL} download="Ascent Planner Prompt.md">
          Download .md
        </a>
      </div>

      <textarea
        className="paste"
        placeholder="Paste the CSV from your AI here"
        value={pasted}
        onChange={(e) => setPasted(e.target.value)}
        rows={5}
      />
      <p className="muted small">
        Blocks titled "Firefly ..." go into your jar when you finish them with a photo.
      </p>
      {status && <p className="error small">{status}</p>}
      <div className="row-buttons end">
        <button onClick={onClose}>{welcome ? "I'll do it later" : "Close"}</button>
        <button className="primary" onClick={importPasted} disabled={!pasted.trim()}>
          Import plan
        </button>
      </div>
    </dialog>
  );
}
