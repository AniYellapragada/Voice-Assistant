import { useEffect, useState } from "react";
import { dispatch, fetchStocksHistory } from "../api";
import Sparkline from "../components/Sparkline";

export default function StocksSection({ token }: { token: string }) {
  const [prices, setPrices] = useState<string[]>([]);
  const [history, setHistory] = useState<Record<string, number[]>>({});
  const [digest, setDigest] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function refresh() {
    setLoading(true);
    setError("");
    try {
      const [result, hist] = await Promise.all([dispatch(token, "daily digest"), fetchStocksHistory(token)]);
      setPrices(result.prices ?? []);
      setDigest(result.reply);
      setHistory(hist);
    } catch {
      setError("Couldn't reach the Stocks agent.");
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
        <h1>Stocks</h1>
        <button className="refresh-btn" onClick={refresh} disabled={loading}>
          {loading ? "Refreshing…" : "Refresh"}
        </button>
      </div>

      <div className="ticker-row">
        {prices.map((line) => {
          const ticker = line.split(":")[0].trim();
          const isDown = line.includes("(-");
          const values = history[ticker] ?? [];
          return (
            <div className={`ticker-card ${isDown ? "down" : "up"}`} key={line}>
              <div className="ticker-card-top">
                <span>{line}</span>
                {values.length > 1 && <Sparkline values={values} width={90} height={26} />}
              </div>
            </div>
          );
        })}
        {!loading && prices.length === 0 && !error && (
          <p className="dim">No tickers configured — add some to data/watchlist.json.</p>
        )}
      </div>

      {error && <div className="section-error">{error}</div>}
      {digest && (
        <div className="panel digest-panel">
          <h2>Digest</h2>
          <p>{digest}</p>
        </div>
      )}
    </div>
  );
}
