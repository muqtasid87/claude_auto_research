import json
import logging
from typing import List
from sqlalchemy.orm import Session

from backend.models import Paper
from backend.tools.arxiv_tool import fetch_papers
from backend.tools.llm_tool import call_llm

logger = logging.getLogger(__name__)

_SUMMARIZE_SYSTEM = (
    "You are a research assistant. Respond ONLY with valid JSON, no markdown fences, no extra text."
)

_SUMMARIZE_PROMPT = """\
Given the paper title and abstract below, extract structured information.

Title: {title}

Abstract: {abstract}

Return a JSON object with exactly these keys:
{{
  "summary": "2-3 sentence TL;DR of the main contribution and method",
  "related_works": "Key prior research areas or works this builds on (1-2 sentences)",
  "future_work": "Open problems, limitations, or directions to build on top of this (1-2 sentences)",
  "skills_required": ["skill1", "skill2", "skill3"],
  "industry_relevance": "Relevance to real-world / industry applications, especially in AI/ML engineering (1 sentence)"
}}"""


def _parse_llm_json(raw: str) -> dict:
    text = raw.strip()
    # Strip markdown code fences if present
    if "```json" in text:
        text = text.split("```json", 1)[1].split("```", 1)[0].strip()
    elif "```" in text:
        text = text.split("```", 1)[1].split("```", 1)[0].strip()
    return json.loads(text)


async def _summarize_paper(title: str, abstract: str) -> dict:
    try:
        raw = await call_llm(
            _SUMMARIZE_PROMPT.format(title=title, abstract=abstract),
            system=_SUMMARIZE_SYSTEM,
            max_tokens=600,
        )
        return _parse_llm_json(raw)
    except Exception as exc:
        logger.warning("Summarization failed for '%s': %s", title[:60], exc)
        return {
            "summary": None,
            "related_works": None,
            "future_work": None,
            "skills_required": [],
            "industry_relevance": None,
        }


async def ingest_topic(
    topic: str, max_results: int, db: Session, summarize: bool = True
) -> List[Paper]:
    """Fetch papers from ArXiv, store new ones, optionally summarize them."""
    raw_papers = fetch_papers(topic, max_results)
    stored: List[Paper] = []

    for raw in raw_papers:
        existing = db.query(Paper).filter(Paper.id == raw["id"]).first()
        if existing:
            # Attach topic if not already tagged
            topics = list(existing.topics or [])
            if topic not in topics:
                topics.append(topic)
                existing.topics = topics
                db.commit()
            stored.append(existing)
            continue

        paper = Paper(
            id=raw["id"],
            title=raw["title"],
            authors=raw["authors"],
            abstract=raw["abstract"],
            published_at=raw["published_at"],
            arxiv_url=raw["arxiv_url"],
            pdf_url=raw["pdf_url"],
            topics=[topic],
            bookmarked=False,
            user_notes="",
            user_tags=[],
            summarized=False,
        )
        db.add(paper)
        db.commit()
        db.refresh(paper)

        if summarize:
            data = await _summarize_paper(raw["title"], raw["abstract"])
            paper.summary = data.get("summary")
            paper.related_works = data.get("related_works")
            paper.future_work = data.get("future_work")
            paper.skills_required = data.get("skills_required", [])
            paper.industry_relevance = data.get("industry_relevance")
            paper.summarized = True
            db.commit()

        stored.append(paper)

    return stored
