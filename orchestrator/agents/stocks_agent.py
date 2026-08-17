import json
from pathlib import Path

import yfinance as yf

from agents.base import Agent
from gemini import GeminiLLM
from llm import LLMClient
from websearch import search_as_text

WATCHLIST_PATH = Path(__file__).parent.parent / "data" / "watchlist.json"


class StocksAgent(Agent):
    """Three-step split so specific holdings never reach any cloud provider:
    1. DuckDuckGo (free, keyless, not an AI provider) searches for GENERAL
       market news — no tickers, no portfolio info in that query.
    2. Gemini writes up those raw search results into a market summary.
    3. yfinance (direct call to Yahoo Finance) fetches real price data for
       tickers read from the local-only watchlist.json.
    4. The local model combines the market summary with your specific prices
       and writes the actual digest — your holdings only ever meet Gemini's
       output on this machine, never inside a request Gemini itself sees."""

    name = "stocks"
    keywords = ["stock", "stocks", "market", "prediction", "watchlist"]

    def __init__(self, local_llm: LLMClient, cloud_llm: GeminiLLM):
        self._local = local_llm
        self._cloud = cloud_llm

    def _load_watchlist(self) -> list[str]:
        if not WATCHLIST_PATH.exists():
            return []
        return json.loads(WATCHLIST_PATH.read_text()).get("tickers", [])

    def _fetch_prices(self, tickers: list[str]) -> list[str]:
        lines = []
        for ticker in tickers:
            try:
                info = yf.Ticker(ticker).fast_info
                change_pct = (info.last_price - info.previous_close) / info.previous_close * 100
                lines.append(f"{ticker}: ${info.last_price:.2f} ({change_pct:+.2f}% today)")
            except Exception:
                lines.append(f"{ticker}: price unavailable")
        return lines

    def handle(self, text: str) -> dict:
        tickers = self._load_watchlist()
        if not tickers:
            return {
                "agent": self.name,
                "reply": f"No tickers configured — add some to {WATCHLIST_PATH}.",
                "status": "not_configured",
            }

        price_lines = self._fetch_prices(tickers)

        # Deliberately generic — no ticker symbols or portfolio composition
        # in this query, so neither DuckDuckGo nor Gemini ever learns what
        # you hold.
        raw_results = search_as_text("stock market news today major movers")
        if raw_results == "No search results found.":
            # DuckDuckGo's unofficial HTML endpoint rate-limits under heavy
            # use — don't ask Gemini to "summarize" an empty result set, since
            # it'll happily generate plausible-sounding market commentary
            # that isn't grounded in anything. Skip straight to prices-only.
            market_news = "No market news available right now (search was rate-limited or returned nothing)."
        else:
            market_news = self._cloud.generate(
                f"Search results:\n{raw_results}\n\n"
                "Summarize today's overall stock market sentiment and any major "
                "market-moving news in 3-4 sentences.",
                system="You are a financial news summarizer. Be factual and concise.",
            )

        digest = self._local.generate(
            "General market news:\n"
            f"{market_news}\n\n"
            "My watchlist prices today:\n"
            f"{chr(10).join(price_lines)}\n\n"
            "Write a short personalized digest connecting the general market "
            "news to my specific holdings where relevant. If market news is "
            "unavailable, say so plainly instead of inventing context — "
            "report on the price data alone.",
            system="You are Jarvis. Be concise, 3-5 sentences. Never state something as fact "
            "unless it's actually present in the data you were given.",
        )
        return {"agent": self.name, "reply": digest, "prices": price_lines, "status": "ok"}
