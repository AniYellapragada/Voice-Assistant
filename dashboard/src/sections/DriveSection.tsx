import { FormEvent, useState } from "react";
import { dispatch } from "../api";

export default function DriveSection({ token }: { token: string }) {
  const [query, setQuery] = useState("");
  const [files, setFiles] = useState<string[]>([]);
  const [summary, setSummary] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [searched, setSearched] = useState(false);

  async function runSearch(e: FormEvent) {
    e.preventDefault();
    if (!query.trim()) return;
    setLoading(true);
    setError("");
    setSearched(true);
    try {
      const result = await dispatch(token, `find ${query}`);
      if (result.status === "not_configured") {
        setError(result.reply);
        setFiles([]);
        setSummary("");
      } else {
        setFiles(result.files ?? []);
        setSummary(result.reply);
      }
    } catch {
      setError("Couldn't reach the Drive agent.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="section">
      <div className="section-header">
        <h1>Drive</h1>
      </div>

      <form className="text-input-row section-search" onSubmit={runSearch}>
        <input
          placeholder="Find a document…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          autoFocus
        />
        <button type="submit" disabled={loading}>
          {loading ? "Searching…" : "Search"}
        </button>
      </form>

      {error && <div className="section-error">{error}</div>}
      {summary && (
        <div className="panel digest-panel">
          <p>{summary}</p>
        </div>
      )}

      <div className="card-list">
        {files.map((line, i) => (
          <div className="list-card" key={i}>
            {line.replace(/^-\s*/, "")}
          </div>
        ))}
      </div>

      {!searched && <p className="dim">Search your Drive above — nothing is fetched until you ask.</p>}
    </div>
  );
}
