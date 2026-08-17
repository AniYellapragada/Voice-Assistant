import { FormEvent, useEffect, useState } from "react";
import { approveAction, denyAction, dispatch, DispatchResult } from "../api";

const QUICK_APPS = ["VS Code", "GitHub", "Antigravity", "Claude"];

export default function DevelopmentSection({ token }: { token: string }) {
  const [pending, setPending] = useState<DispatchResult | null>(null);
  const [lastResult, setLastResult] = useState("");
  const [command, setCommand] = useState("");
  const [projectStatus, setProjectStatus] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    dispatch(token, "any stale projects")
      .then((r) => setProjectStatus(r.reply))
      .catch(() => setProjectStatus("Couldn't reach Files & Projects."));
  }, []);

  async function send(text: string) {
    setBusy(true);
    setLastResult("");
    try {
      const result = await dispatch(token, text);
      if (result.status === "needs_approval") {
        setPending(result);
      } else {
        setLastResult(result.reply);
      }
    } catch {
      setLastResult("Request failed.");
    } finally {
      setBusy(false);
    }
  }

  async function respond(approve: boolean) {
    if (!pending?.approval_id) return;
    setBusy(true);
    try {
      const result = approve ? await approveAction(token, pending.approval_id) : await denyAction(token, pending.approval_id);
      setLastResult(result.reply);
    } catch {
      setLastResult("Couldn't resolve that action.");
    } finally {
      setPending(null);
      setBusy(false);
    }
  }

  function handleCommandSubmit(e: FormEvent) {
    e.preventDefault();
    if (!command.trim()) return;
    send(command);
    setCommand("");
  }

  return (
    <div className="section">
      <div className="section-header">
        <h1>Development</h1>
      </div>

      <div className="panel">
        <h2>Open an app</h2>
        <div className="quick-actions" style={{ justifyContent: "flex-start", margin: 0 }}>
          {QUICK_APPS.map((app) => (
            <button key={app} onClick={() => send(`open ${app}`)} disabled={busy}>
              {app}
            </button>
          ))}
          <button onClick={() => send("screenshot")} disabled={busy}>
            Screenshot (local OCR)
          </button>
        </div>
      </div>

      <div className="panel">
        <h2>Run a command</h2>
        <p className="dim" style={{ marginBottom: "0.75rem" }}>
          Everything here requires your approval before it runs — nothing executes automatically.
        </p>
        <form className="text-input-row section-search" onSubmit={handleCommandSubmit}>
          <input
            placeholder='e.g. "open spotify" or "run: dir"'
            value={command}
            onChange={(e) => setCommand(e.target.value)}
          />
          <button type="submit" disabled={busy}>
            Send
          </button>
        </form>
      </div>

      {pending && (
        <div className="panel approval-panel">
          <h2>Approval needed</h2>
          <p>{pending.reply}</p>
          <div className="approval-row" style={{ marginTop: "0.75rem" }}>
            <button className="approve" onClick={() => respond(true)} disabled={busy}>
              Approve
            </button>
            <button className="deny" onClick={() => respond(false)} disabled={busy}>
              Deny
            </button>
          </div>
        </div>
      )}

      {lastResult && (
        <div className="panel digest-panel">
          <h2>Result</h2>
          <p>{lastResult}</p>
        </div>
      )}

      <div className="panel digest-panel">
        <h2>Files &amp; Projects</h2>
        <p>{projectStatus || "Loading…"}</p>
      </div>
    </div>
  );
}
