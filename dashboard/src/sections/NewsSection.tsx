import { FormEvent, useEffect, useState } from "react";
import { dispatch } from "../api";

export default function NewsSection({ token }: { token: string }) {
  const [headlines, setHeadlines] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [trendTopic, setTrendTopic] = useState("");
  const [trendResult, setTrendResult] = useState("");
  const [trendLoading, setTrendLoading] = useState(false);

  async function refresh() {
    setLoading(true);
    setError("");
    try {
      const result = await dispatch(token, "today's top news headlines");
      setHeadlines(result.reply);
    } catch {
      setError("Couldn't reach the News agent.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    refresh();
  }, []);

  async function runTrend(e: FormEvent) {
    e.preventDefault();
    if (!trendTopic.trim()) return;
    setTrendLoading(true);
    try {
      const result = await dispatch(token, `trending topics in ${trendTopic}`);
      setTrendResult(result.reply);
    } catch {
      setTrendResult("Couldn't reach the News agent.");
    } finally {
      setTrendLoading(false);
    }
  }

  return (
    <div className="section">
      <div className="section-header">
        <h1>News</h1>
        <button className="refresh-btn" onClick={refresh} disabled={loading}>
          {loading ? "Refreshing…" : "Refresh"}
        </button>
      </div>

      {error && <div className="section-error">{error}</div>}
      {headlines && (
        <div className="panel digest-panel">
          <h2>Today's headlines</h2>
          <p style={{ whiteSpace: "pre-wrap" }}>{headlines}</p>
        </div>
      )}

      <div className="panel">
        <h2>Trend research</h2>
        <form className="text-input-row section-search" onSubmit={runTrend}>
          <input
            placeholder="Topic to research trends on…"
            value={trendTopic}
            onChange={(e) => setTrendTopic(e.target.value)}
          />
          <button type="submit" disabled={trendLoading}>
            {trendLoading ? "Researching…" : "Research"}
          </button>
        </form>
        {trendResult && <p style={{ marginTop: "0.75rem" }}>{trendResult}</p>}
      </div>
    </div>
  );
}
