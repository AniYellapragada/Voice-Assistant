import { useEffect, useState } from "react";
import { dispatch, fetchJobs, JobListing } from "../api";
import MeterBar from "../components/MeterBar";

const STATUS_COLORS: Record<string, string> = {
  applied: "status-good",
  found: "status-neutral",
  rejected: "status-danger",
};

const METER_VARIANTS: Record<string, "good" | "neutral" | "danger"> = {
  applied: "good",
  found: "neutral",
  rejected: "danger",
};

export default function JobHuntSection({ token }: { token: string }) {
  const [jobs, setJobs] = useState<JobListing[]>([]);
  const [loading, setLoading] = useState(true);
  const [actionResult, setActionResult] = useState("");
  const [busy, setBusy] = useState(false);

  async function refreshJobs() {
    setLoading(true);
    try {
      const data = await fetchJobs(token);
      setJobs(data);
    } catch {
      setActionResult("Couldn't load job listings.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    refreshJobs();
  }, []);

  async function runAction(text: string) {
    setBusy(true);
    setActionResult("");
    try {
      const result = await dispatch(token, text);
      setActionResult(result.reply);
      if (text.includes("start job search")) {
        // The search runs in the background for several minutes — refresh
        // the table now to reflect that a run started, not to catch results
        // that don't exist yet.
        await refreshJobs();
      }
    } catch {
      setActionResult("Request failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="section">
      <div className="section-header">
        <h1>Job Hunt</h1>
        <div style={{ display: "flex", gap: "0.5rem" }}>
          <button className="refresh-btn" onClick={refreshJobs} disabled={loading}>
            Refresh
          </button>
        </div>
      </div>

      <div className="quick-actions" style={{ justifyContent: "flex-start", margin: "0 0 1.25rem" }}>
        <button onClick={() => runAction("start job search")} disabled={busy}>
          Start job search (uses paid Hyperbrowser sessions)
        </button>
        <button onClick={() => runAction("synthesize patterns in my job search")} disabled={busy}>
          Synthesize patterns
        </button>
      </div>

      {actionResult && (
        <div className="panel digest-panel">
          <p>{actionResult}</p>
        </div>
      )}

      {jobs.length > 0 && (
        <div className="panel">
          <h2>Status breakdown</h2>
          {Object.entries(
            jobs.reduce<Record<string, number>>((acc, j) => {
              acc[j.status] = (acc[j.status] ?? 0) + 1;
              return acc;
            }, {})
          ).map(([status, count]) => (
            <MeterBar
              key={status}
              label={status}
              value={count}
              percent={(count / jobs.length) * 100}
              variant={METER_VARIANTS[status] ?? "neutral"}
            />
          ))}
        </div>
      )}

      <div className="table-wrap">
        <table className="job-table">
          <thead>
            <tr>
              <th>Role</th>
              <th>Company</th>
              <th>Location</th>
              <th>Salary</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {jobs.map((job, i) => (
              <tr key={i}>
                <td>
                  <a href={job.job_url} target="_blank" rel="noreferrer">
                    {job.job_title}
                  </a>
                </td>
                <td>{job.company}</td>
                <td>{job.location}</td>
                <td>{job.salary_range || "—"}</td>
                <td>
                  <span className={`status-pill ${STATUS_COLORS[job.status] ?? "status-neutral"}`}>
                    {job.status}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!loading && jobs.length === 0 && (
          <p className="dim">No jobs tracked yet — start a search above.</p>
        )}
      </div>
    </div>
  );
}
