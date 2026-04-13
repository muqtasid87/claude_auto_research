from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Optional

from backend.database import engine, get_db
from backend.models import Paper
from backend.database import Base
from backend.schemas import PaperOut, FetchRequest, BookmarkUpdate, NoteUpdate
from backend.agents.ingestion_agent import ingest_topic

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Claude Auto Research", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


# ── Papers ────────────────────────────────────────────────────────────────────

@app.post("/papers/fetch")
async def fetch_papers_endpoint(req: FetchRequest, db: Session = Depends(get_db)):
    """Fetch papers from ArXiv for a topic and (optionally) summarize them."""
    papers = await ingest_topic(req.topic, req.max_results, db, req.summarize)
    return {"fetched": len(papers), "topic": req.topic}


@app.get("/papers", response_model=List[PaperOut])
def list_papers(
    topic: Optional[str] = Query(None),
    bookmarked: Optional[bool] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    q = db.query(Paper)
    if topic:
        # SQLite stores JSON as text; LIKE search is reliable for MVP
        q = q.filter(Paper.topics.like(f'%"{topic}"%'))
    if bookmarked is not None:
        q = q.filter(Paper.bookmarked == bookmarked)
    q = q.order_by(Paper.published_at.desc())
    return q.offset(offset).limit(limit).all()


@app.get("/papers/{paper_id}", response_model=PaperOut)
def get_paper(paper_id: str, db: Session = Depends(get_db)):
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    return paper


@app.post("/papers/{paper_id}/bookmark")
def toggle_bookmark(paper_id: str, body: BookmarkUpdate, db: Session = Depends(get_db)):
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    paper.bookmarked = body.bookmarked
    db.commit()
    return {"id": paper_id, "bookmarked": paper.bookmarked}


@app.post("/papers/{paper_id}/notes")
def update_notes(paper_id: str, body: NoteUpdate, db: Session = Depends(get_db)):
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    paper.user_notes = body.notes
    paper.user_tags = body.tags
    db.commit()
    return {"id": paper_id, "notes": paper.user_notes, "tags": paper.user_tags}


# ── Bookmarks ─────────────────────────────────────────────────────────────────

@app.get("/bookmarks", response_model=List[PaperOut])
def list_bookmarks(db: Session = Depends(get_db)):
    return (
        db.query(Paper)
        .filter(Paper.bookmarked == True)
        .order_by(Paper.published_at.desc())
        .all()
    )


# ── Topics ────────────────────────────────────────────────────────────────────

@app.get("/topics")
def list_topics(db: Session = Depends(get_db)):
    rows = db.query(Paper.topics).all()
    seen = set()
    for (t,) in rows:
        for topic in (t or []):
            seen.add(topic)
    return sorted(seen)
