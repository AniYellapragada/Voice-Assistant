const ORCHESTRATOR_URL = import.meta.env.VITE_ORCHESTRATOR_URL ?? "http://localhost:8000";

export interface AgentStatus {
  name: string;
  online: boolean;
}

export interface DispatchResult {
  agent: string;
  reply: string;
  status?: string;
  approval_id?: string;
  unread?: string[];
  files?: string[];
  prices?: string[];
  events?: string[];
}

export interface JobListing {
  company: string;
  job_title: string;
  location: string;
  job_url: string;
  salary_range: string;
  status: string;
  last_updated: string;
}

export async function checkAuthStatus(): Promise<boolean> {
  const res = await fetch(`${ORCHESTRATOR_URL}/auth/status`);
  if (!res.ok) throw new Error("Can't reach the orchestrator");
  const data = await res.json();
  return data.configured as boolean;
}

export async function register(username: string, password: string): Promise<string> {
  const res = await fetch(`${ORCHESTRATOR_URL}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!res.ok) {
    const data = await res.json().catch(() => null);
    throw new Error(data?.detail ?? "Couldn't create the account");
  }
  const data = await res.json();
  return data.token as string;
}

export async function login(username: string, password: string): Promise<string> {
  const res = await fetch(`${ORCHESTRATOR_URL}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!res.ok) throw new Error("Invalid username or password");
  const data = await res.json();
  return data.token as string;
}

export async function fetchAgents(token: string): Promise<AgentStatus[]> {
  const res = await fetch(`${ORCHESTRATOR_URL}/agents`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) throw new Error("Session expired");
  const data = await res.json();
  return data.agents as AgentStatus[];
}

export async function transcribeAudio(token: string, audio: Blob): Promise<string> {
  const form = new FormData();
  form.append("file", audio, "recording.webm");
  const res = await fetch(`${ORCHESTRATOR_URL}/transcribe`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
    body: form,
  });
  if (!res.ok) throw new Error("Transcription failed");
  const data = await res.json();
  return data.text as string;
}

export async function speak(token: string, text: string): Promise<Blob> {
  const res = await fetch(`${ORCHESTRATOR_URL}/speak`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
    body: JSON.stringify({ text }),
  });
  if (!res.ok) throw new Error("Text-to-speech failed");
  return res.blob();
}

export async function dispatch(token: string, text: string): Promise<DispatchResult> {
  const res = await fetch(`${ORCHESTRATOR_URL}/dispatch`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
    body: JSON.stringify({ text }),
  });
  if (!res.ok) throw new Error("Session expired");
  return (await res.json()) as DispatchResult;
}

export async function approveAction(token: string, approvalId: string): Promise<DispatchResult> {
  const res = await fetch(`${ORCHESTRATOR_URL}/approve/${approvalId}`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) throw new Error("Couldn't approve — it may have already been handled or expired.");
  return (await res.json()) as DispatchResult;
}

export async function denyAction(token: string, approvalId: string): Promise<DispatchResult> {
  const res = await fetch(`${ORCHESTRATOR_URL}/deny/${approvalId}`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) throw new Error("Couldn't deny — it may have already been handled or expired.");
  return (await res.json()) as DispatchResult;
}

export async function fetchJobs(token: string): Promise<JobListing[]> {
  const res = await fetch(`${ORCHESTRATOR_URL}/jobs`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) throw new Error("Session expired");
  const data = await res.json();
  return data.jobs as JobListing[];
}

export async function fetchStocksHistory(token: string): Promise<Record<string, number[]>> {
  const res = await fetch(`${ORCHESTRATOR_URL}/stocks/history`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) throw new Error("Session expired");
  const data = await res.json();
  return data.history as Record<string, number[]>;
}

export async function morningBriefing(token: string): Promise<DispatchResult[]> {
  const res = await fetch(`${ORCHESTRATOR_URL}/workflows/morning-briefing`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) throw new Error("Session expired");
  const data = await res.json();
  return data.result as DispatchResult[];
}
