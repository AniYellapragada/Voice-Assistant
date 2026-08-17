import { useEffect, useState } from "react";
import { dispatch } from "../api";

export default function GmailSection({ token }: { token: string }) {
  const [unread, setUnread] = useState<string[]>([]);
  const [summary, setSummary] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function refresh() {
    setLoading(true);
    setError("");
    try {
      const result = await dispatch(token, "check my email");
      if (result.status === "not_configured") {
        setError(result.reply);
        setUnread([]);
        setSummary("");
      } else {
        setUnread(result.unread ?? []);
        setSummary(result.reply);
      }
    } catch {
      setError("Couldn't reach the Gmail agent.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    refresh();
  }, []);

  return (
    <div className="section">
      <div className="section-header">
        <h1>Gmail</h1>
        <button className="refresh-btn" onClick={refresh} disabled={loading}>
          {loading ? "Checking…" : "Refresh"}
        </button>
      </div>

      {error && <div className="section-error">{error}</div>}
      {summary && (
        <div className="panel digest-panel">
          <h2>Summary</h2>
          <p>{summary}</p>
        </div>
      )}

      <div className="card-list">
        {unread.map((line, i) => (
          <div className="list-card" key={i}>
            {line.replace(/^-\s*/, "")}
          </div>
        ))}
        {!loading && unread.length === 0 && !error && <p className="dim">No unread messages.</p>}
      </div>
    </div>
  );
}
