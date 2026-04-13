"""
ArXiv paper fetcher using the public ArXiv API directly (no external deps).
Docs: https://info.arxiv.org/help/api/basics.html
"""

import xml.etree.ElementTree as ET
from datetime import datetime
from typing import List, Dict
import httpx

ARXIV_API = "https://export.arxiv.org/api/query"
_NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "arxiv": "http://arxiv.org/schemas/atom",
}


def _parse_entry(entry: ET.Element) -> Dict:
    def text(tag: str) -> str:
        el = entry.find(tag, _NS)
        return (el.text or "").strip() if el is not None else ""

    # ArXiv ID: "http://arxiv.org/abs/2401.12345v1" → "2401.12345v1"
    entry_id = text("atom:id").split("/")[-1]

    authors = [
        (a.find("atom:name", _NS).text or "").strip()
        for a in entry.findall("atom:author", _NS)
        if a.find("atom:name", _NS) is not None
    ]

    pub_raw = text("atom:published")
    try:
        published_at = datetime.fromisoformat(pub_raw.replace("Z", "+00:00"))
    except ValueError:
        published_at = None

    pdf_url = ""
    for link in entry.findall("atom:link", _NS):
        if link.attrib.get("type") == "application/pdf":
            pdf_url = link.attrib.get("href", "")
            break

    return {
        "id": entry_id,
        "title": " ".join(text("atom:title").split()),  # normalise whitespace
        "authors": authors,
        "abstract": " ".join(text("atom:summary").split()),
        "published_at": published_at,
        "arxiv_url": text("atom:id"),
        "pdf_url": pdf_url,
    }


def fetch_papers(topic: str, max_results: int = 10) -> List[Dict]:
    """Fetch recent papers from ArXiv matching *topic*."""
    params = {
        "search_query": f"all:{topic}",
        "start": 0,
        "max_results": max_results,
        "sortBy": "submittedDate",
        "sortOrder": "descending",
    }
    response = httpx.get(ARXIV_API, params=params, timeout=30.0)
    response.raise_for_status()

    root = ET.fromstring(response.text)
    entries = root.findall("atom:entry", _NS)
    return [_parse_entry(e) for e in entries]
