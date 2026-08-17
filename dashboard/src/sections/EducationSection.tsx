import { FormEvent, useEffect, useState } from "react";
import { dispatch } from "../api";

export default function EducationSection({ token }: { token: string }) {
  const [challenge, setChallenge] = useState("");
  const [loading, setLoading] = useState(true);
  const [topic, setTopic] = useState("");
  const [research, setResearch] = useState("");
  const [researching, setResearching] = useState(false);

  useEffect(() => {
    dispatch(token, "today's leetcode daily challenge")
      .then((r) => setChallenge(r.reply))
      .catch(() => setChallenge("Couldn't reach the Education agent."))
      .finally(() => setLoading(false));
  }, []);

  async function runResearch(e: FormEvent) {
    e.preventDefault();
    if (!topic.trim()) return;
    setResearching(true);
    try {
      const result = await dispatch(token, `explain ${topic}`);
      setResearch(result.reply);
    } catch {
      setResearch("Couldn't reach the Education agent.");
    } finally {
      setResearching(false);
    }
  }

  return (
    <div className="section">
      <div className="section-header">
        <h1>Education</h1>
      </div>

      <div className="panel digest-panel">
        <h2>Today's LeetCode challenge</h2>
        <p>{loading ? "Loading…" : challenge}</p>
      </div>

      <div className="panel">
        <h2>Research a topic</h2>
        <p className="dim" style={{ marginBottom: "0.75rem" }}>
          Pulls from arXiv papers, YouTube video transcripts, and web search.
        </p>
        <form className="text-input-row section-search" onSubmit={runResearch}>
          <input
            placeholder="What do you want to learn about?"
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
          />
          <button type="submit" disabled={researching}>
            {researching ? "Researching…" : "Research"}
          </button>
        </form>
        {research && <p style={{ marginTop: "0.75rem" }}>{research}</p>}
      </div>
    </div>
  );
}
