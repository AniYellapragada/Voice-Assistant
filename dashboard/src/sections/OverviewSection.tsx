import { useEffect, useRef, useState } from "react";
import {
  AgentStatus,
  approveAction,
  denyAction,
  dispatch,
  fetchAgents,
  morningBriefing,
  speak,
  transcribeAudio,
} from "../api";
import AgentConstellation from "../components/AgentConstellation";

const AGENT_LABELS: Record<string, string> = {
  gmail: "Gmail",
  calendar: "Calendar",
  drive: "Drive",
  stocks: "Stocks",
  news: "News",
  education: "Education / LeetCode",
  canvas_study: "Canvas Study",
  job_application: "Job Application",
  games: "Games",
  files_projects: "Files & Projects",
  home_automation: "Home Automation (deferred)",
  system_control: "System Control",
  general_knowledge: "General Knowledge",
};

const QUICK_ACTIONS: { label: string; kind: "dispatch" | "briefing" }[] = [
  { label: "Morning briefing", kind: "briefing" },
  { label: "Check my email", kind: "dispatch" },
  { label: "What's on my calendar", kind: "dispatch" },
  { label: "Today's stock digest", kind: "dispatch" },
  { label: "Give me the news", kind: "dispatch" },
  { label: "LeetCode problem for today", kind: "dispatch" },
  { label: "Job search status", kind: "dispatch" },
];

interface TranscriptEntry {
  from: "you" | "jarvis";
  text: string;
  agent?: string;
  approvalId?: string;
  approvalResolved?: boolean;
}

export default function OverviewSection({ token, onLogout }: { token: string; onLogout: () => void }) {
  const [agents, setAgents] = useState<AgentStatus[]>([]);
  const [transcript, setTranscript] = useState<TranscriptEntry[]>([
    { from: "jarvis", text: "Good evening. Jarvis systems online and awaiting your command." },
  ]);
  const [inputText, setInputText] = useState("");
  const [listening, setListening] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);

  useEffect(() => {
    fetchAgents(token)
      .then(setAgents)
      .catch(() => onLogout());
  }, [token]);

  async function send(text: string) {
    if (!text.trim()) return;
    setTranscript((t) => [...t, { from: "you", text }]);
    setInputText("");
    try {
      const result = await dispatch(token, text);
      setTranscript((t) => [
        ...t,
        {
          from: "jarvis",
          text: result.reply,
          agent: result.agent,
          approvalId: result.status === "needs_approval" ? result.approval_id : undefined,
        },
      ]);
      speak(token, result.reply)
        .then((audio) => new Audio(URL.createObjectURL(audio)).play())
        .catch(() => {});
    } catch {
      onLogout();
    }
  }

  async function respondToApproval(entryIndex: number, approvalId: string, approve: boolean) {
    setTranscript((t) => t.map((e, i) => (i === entryIndex ? { ...e, approvalResolved: true } : e)));
    try {
      const result = approve ? await approveAction(token, approvalId) : await denyAction(token, approvalId);
      setTranscript((t) => [...t, { from: "jarvis", text: result.reply, agent: result.agent }]);
      speak(token, result.reply)
        .then((audio) => new Audio(URL.createObjectURL(audio)).play())
        .catch(() => {});
    } catch (err) {
      setTranscript((t) => [
        ...t,
        { from: "jarvis", text: err instanceof Error ? err.message : "Something went wrong." },
      ]);
    }
  }

  async function runBriefing() {
    setTranscript((t) => [...t, { from: "you", text: "Morning briefing" }]);
    try {
      const results = await morningBriefing(token);
      setTranscript((t) => [
        ...t,
        ...results.map((r) => ({ from: "jarvis" as const, text: r.reply, agent: r.agent })),
      ]);
      const combined = results.map((r) => r.reply).join(" ");
      speak(token, combined)
        .then((audio) => new Audio(URL.createObjectURL(audio)).play())
        .catch(() => {});
    } catch {
      onLogout();
    }
  }

  async function toggleMic() {
    if (listening) {
      recorderRef.current?.stop();
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia) {
      alert("This browser can't access the microphone — type your request instead.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      chunksRef.current = [];
      recorder.ondataavailable = (e) => chunksRef.current.push(e.data);
      recorder.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        setListening(false);
        setTranscribing(true);
        try {
          const blob = new Blob(chunksRef.current, { type: "audio/webm" });
          const text = await transcribeAudio(token, blob);
          if (text.trim()) await send(text);
        } catch {
          setTranscript((t) => [...t, { from: "jarvis", text: "Couldn't transcribe that — try again." }]);
        } finally {
          setTranscribing(false);
        }
      };
      recorder.start();
      recorderRef.current = recorder;
      setListening(true);
    } catch {
      alert("Microphone access was denied.");
    }
  }

  const onlineCount = agents.filter((a) => a.online).length;

  return (
    <div className="grid">
      <aside className="left-panel">
        <section className="panel">
          <h2>System Telemetry</h2>
          <div className="telemetry-grid">
            <div className="stat">
              <span className="stat-label">Local LLM</span>
              <span className="stat-value">Ready</span>
            </div>
            <div className="stat">
              <span className="stat-label">Signal</span>
              <span className="stat-value">Stable</span>
            </div>
            <div className="stat">
              <span className="stat-label">Agents online</span>
              <span className="stat-value">
                {onlineCount}/{Object.keys(AGENT_LABELS).length}
              </span>
            </div>
            <div className="stat">
              <span className="stat-label">Network</span>
              <span className="stat-value">Online</span>
            </div>
          </div>
        </section>

        <section className="panel constellation-panel">
          <h2>Agent Network</h2>
          <AgentConstellation
            nodes={Object.entries(AGENT_LABELS).map(([key, label]) => ({
              key,
              label: label.split(" / ")[0].split(" (")[0].split(" ")[0],
              online: agents.some((a) => a.name === key && a.online),
            }))}
          />
        </section>

        <section className="panel agent-list">
          <h2>Active Modules ({Object.keys(AGENT_LABELS).length})</h2>
          {Object.entries(AGENT_LABELS).map(([key, label]) => {
            const isOnline = agents.some((a) => a.name === key && a.online);
            return (
              <div className="agent-row" key={key}>
                <span>{label}</span>
                <span className={`dot ${isOnline ? "dot-on" : "dot-off"}`} />
              </div>
            );
          })}
        </section>
      </aside>

      <main className="center-panel">
        <div className="welcome">WELCOME BACK</div>
        <h1>How can I help you?</h1>
        <button className={`orb ${listening ? "orb-active" : ""}`} onClick={toggleMic} aria-label="Activate microphone">
          🎙
        </button>
        <div className="orb-status">
          {listening ? "LISTENING… TAP TO STOP" : transcribing ? "TRANSCRIBING…" : "TAP THE CORE TO ACTIVATE"}
        </div>

        <form
          className="text-input-row"
          onSubmit={(e) => {
            e.preventDefault();
            send(inputText);
          }}
        >
          <input placeholder="Or type a request…" value={inputText} onChange={(e) => setInputText(e.target.value)} />
          <button type="submit">Send</button>
        </form>

        <div className="quick-actions">
          {QUICK_ACTIONS.map((action) => (
            <button key={action.label} onClick={() => (action.kind === "briefing" ? runBriefing() : send(action.label))}>
              {action.label}
            </button>
          ))}
        </div>
      </main>

      <aside className="right-panel panel">
        <h2>Live Transcript</h2>
        <div className="transcript">
          {transcript.map((entry, i) => (
            <div className={`bubble ${entry.from}`} key={i}>
              {entry.agent && <div className="bubble-agent">{AGENT_LABELS[entry.agent] ?? entry.agent}</div>}
              {entry.text}
              {entry.approvalId && !entry.approvalResolved && (
                <div className="approval-row">
                  <button className="approve" onClick={() => respondToApproval(i, entry.approvalId!, true)}>
                    Approve
                  </button>
                  <button className="deny" onClick={() => respondToApproval(i, entry.approvalId!, false)}>
                    Deny
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      </aside>
    </div>
  );
}
