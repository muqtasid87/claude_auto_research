from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List


class PaperOut(BaseModel):
    id: str
    title: str
    authors: Optional[List[str]] = []
    abstract: Optional[str] = ""
    published_at: Optional[datetime] = None
    arxiv_url: Optional[str] = ""
    pdf_url: Optional[str] = ""
    topics: Optional[List[str]] = []
    summary: Optional[str] = None
    related_works: Optional[str] = None
    future_work: Optional[str] = None
    skills_required: Optional[List[str]] = []
    industry_relevance: Optional[str] = None
    bookmarked: bool = False
    user_notes: Optional[str] = ""
    user_tags: Optional[List[str]] = []
    summarized: bool = False
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class FetchRequest(BaseModel):
    topic: str
    max_results: int = 10
    summarize: bool = True


class BookmarkUpdate(BaseModel):
    bookmarked: bool


class NoteUpdate(BaseModel):
    notes: str
    tags: List[str] = []
