import { FormEvent, useEffect, useState } from "react";
import { checkAuthStatus, login, register } from "./api";
import OverviewSection from "./sections/OverviewSection";
import StocksSection from "./sections/StocksSection";
import NewsSection from "./sections/NewsSection";
import EducationSection from "./sections/EducationSection";
import GmailSection from "./sections/GmailSection";
import DriveSection from "./sections/DriveSection";
import DevelopmentSection from "./sections/DevelopmentSection";
import JobHuntSection from "./sections/JobHuntSection";
import HomeAutomationSection from "./sections/HomeAutomationSection";

const NAV_ITEMS = [
  { id: "overview", label: "Overview", icon: "◈" },
  { id: "stocks", label: "Stocks", icon: "📈" },
  { id: "news", label: "News", icon: "📰" },
  { id: "education", label: "Education", icon: "🎓" },
  { id: "gmail", label: "Gmail", icon: "✉" },
  { id: "drive", label: "Drive", icon: "📁" },
  { id: "development", label: "Development", icon: "⌨" },
  { id: "jobhunt", label: "Job Hunt", icon: "💼" },
  { id: "home", label: "Home Automation", icon: "🏠" },
] as const;

type SectionId = (typeof NAV_ITEMS)[number]["id"];

function AuthScreen({ onAuthed }: { onAuthed: (token: string) => void }) {
  const [accountExists, setAccountExists] = useState<boolean | null>(null);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState("");
  const [checkFailed, setCheckFailed] = useState(false);

  useEffect(() => {
    checkAuthStatus()
      .then(setAccountExists)
      .catch(() => setCheckFailed(true));
  }, []);

  async function handleSignIn(e: FormEvent) {
    e.preventDefault();
    setError("");
    try {
      const token = await login(username, password);
      localStorage.setItem("jarvis_token", token);
      onAuthed(token);
    } catch {
      setError("Invalid username or password.");
    }
  }

  async function handleSetPassword(e: FormEvent) {
    e.preventDefault();
    setError("");
    if (password.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }
    if (password !== confirmPassword) {
      setError("Passwords don't match.");
      return;
    }
    try {
      const token = await register(username, password);
      localStorage.setItem("jarvis_token", token);
      onAuthed(token);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Couldn't create the account.");
    }
  }

  if (checkFailed) {
    return (
      <div className="login-screen">
        <div className="login-card">
          <div className="login-badge">J</div>
          <h1>JARVIS</h1>
          <p className="login-error">Can't reach the orchestrator at localhost:8000 — is it running?</p>
        </div>
      </div>
    );
  }

  if (accountExists === null) {
    return (
      <div className="login-screen">
        <div className="login-card">
          <div className="login-badge">J</div>
          <p className="dim">Connecting…</p>
        </div>
      </div>
    );
  }

  if (!accountExists) {
    return (
      <div className="login-screen">
        <form className="login-card" onSubmit={handleSetPassword}>
          <div className="login-badge">J</div>
          <h1>JARVIS</h1>
          <p className="dim">First run — set your dashboard username and password</p>
          <input placeholder="Username" value={username} onChange={(e) => setUsername(e.target.value)} autoFocus />
          <input
            type="password"
            placeholder="Password (min 8 characters)"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
          <input
            type="password"
            placeholder="Confirm password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
          />
          {error && <div className="login-error">{error}</div>}
          <button type="submit">Create account</button>
        </form>
      </div>
    );
  }

  return (
    <div className="login-screen">
      <form className="login-card" onSubmit={handleSignIn}>
        <div className="login-badge">J</div>
        <h1>JARVIS</h1>
        <p className="dim">Sign in to continue</p>
        <input placeholder="Username" value={username} onChange={(e) => setUsername(e.target.value)} autoFocus />
        <input type="password" placeholder="Password" value={password} onChange={(e) => setPassword(e.target.value)} />
        {error && <div className="login-error">{error}</div>}
        <button type="submit">Sign in</button>
      </form>
    </div>
  );
}

function Dashboard({ token, onLogout }: { token: string; onLogout: () => void }) {
  const [section, setSection] = useState<SectionId>("overview");
  const [now, setNow] = useState(new Date());

  useEffect(() => {
    const clock = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(clock);
  }, []);

  return (
    <div className="dashboard">
      <header className="topbar">
        <div className="brand">
          <div className="login-badge small">J</div>
          <div>
            <div className="brand-title">JARVIS</div>
            <div className="brand-sub">PERSONAL AI ASSISTANT</div>
          </div>
        </div>
        <div className="topbar-center">{now.toLocaleTimeString()} &nbsp; SECURE LINK</div>
        <button className="signout" onClick={onLogout}>
          🔒 sign out
        </button>
      </header>

      <div className="app-body">
        <nav className="side-nav">
          {NAV_ITEMS.map((item) => (
            <button
              key={item.id}
              className={`side-nav-item ${section === item.id ? "active" : ""}`}
              onClick={() => setSection(item.id)}
            >
              <span className="side-nav-icon">{item.icon}</span>
              {item.label}
            </button>
          ))}
        </nav>

        <div className="section-content">
          {section === "overview" && <OverviewSection token={token} onLogout={onLogout} />}
          {section === "stocks" && <StocksSection token={token} />}
          {section === "news" && <NewsSection token={token} />}
          {section === "education" && <EducationSection token={token} />}
          {section === "gmail" && <GmailSection token={token} />}
          {section === "drive" && <DriveSection token={token} />}
          {section === "development" && <DevelopmentSection token={token} />}
          {section === "jobhunt" && <JobHuntSection token={token} />}
          {section === "home" && <HomeAutomationSection />}
        </div>
      </div>
    </div>
  );
}

export default function App() {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem("jarvis_token"));

  function logout() {
    localStorage.removeItem("jarvis_token");
    setToken(null);
  }

  return token ? <Dashboard token={token} onLogout={logout} /> : <AuthScreen onAuthed={setToken} />;
}
