from xml.etree import ElementTree

import httpx

ARXIV_URL = "http://export.arxiv.org/api/query"
ATOM_NS = "{http://www.w3.org/2005/Atom}"


def search_papers(query: str, max_results: int = 3) -> list[dict]:
    """Free, keyless — arXiv's own public API. Returns [{title, summary}]."""
    try:
        resp = httpx.get(
            ARXIV_URL,
            params={"search_query": f"all:{query}", "start": 0, "max_results": max_results},
            timeout=15,
            follow_redirects=True,
        )
        resp.raise_for_status()
        root = ElementTree.fromstring(resp.text)
        papers = []
        for entry in root.findall(f"{ATOM_NS}entry"):
            title = entry.findtext(f"{ATOM_NS}title", "").strip()
            summary = entry.findtext(f"{ATOM_NS}summary", "").strip()
            if title:
                papers.append({"title": title, "summary": summary[:400]})
        return papers
    except (httpx.HTTPError, ElementTree.ParseError):
        return []
