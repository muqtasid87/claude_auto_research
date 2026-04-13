from sqlalchemy import Column, String, Text, Boolean, DateTime, JSON
from sqlalchemy.sql import func
from backend.database import Base


class Paper(Base):
    __tablename__ = "papers"

    id = Column(String, primary_key=True)          # arxiv ID, e.g. "2401.12345v1"
    title = Column(String, nullable=False)
    authors = Column(JSON)                          # list of author name strings
    abstract = Column(Text)
    published_at = Column(DateTime)
    arxiv_url = Column(String)
    pdf_url = Column(String)
    topics = Column(JSON, default=list)             # search topics that found this paper

    # AI-generated fields
    summary = Column(Text)                          # TL;DR
    related_works = Column(Text)
    future_work = Column(Text)
    skills_required = Column(JSON, default=list)   # ["Transformers", "PyTorch", ...]
    industry_relevance = Column(Text)

    # User state
    bookmarked = Column(Boolean, default=False)
    user_notes = Column(Text, default="")
    user_tags = Column(JSON, default=list)
    summarized = Column(Boolean, default=False)

    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
