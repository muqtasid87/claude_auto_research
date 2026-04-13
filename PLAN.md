# Claude Auto Research — App Architecture Plan

## Vision

A personal research intelligence platform — **Palantir-ish in spirit** — for an ML/AI
researcher at RUB (Ruhr-Universität Bochum). It continuously monitors ArXiv and other
academic/industry sources, summarizes and connects papers, derives novel research ideas,
tracks thesis alignment with supervisors and German industry partners, and surfaces
actionable intelligence — all through a multi-agent Claude-powered backend.

---

## Core Modules

### 1. Paper Discovery & Summarization Engine
- **ArXiv ingestion** — topic-filtered polling via the ArXiv API
- **Multi-source collation** — AI news RSS feeds, Semantic Scholar, Hugging Face papers, ACL Anthology
- **Per-paper output**:
  - TL;DR summary
  - Related prior works (with links)
  - Future work & open problems extracted from the paper
  - Skills/technical prerequisites required to work on it
  - Industry relevance score (German market focus)
- **Bookmarking** — save papers to personal library with tags

### 2. Research Intelligence & AutoResearch Agent
- **Idea derivation** — given a set of bookmarked papers, generate novel research directions
- **Idea elaboration** — expand a research direction into: hypothesis, measurable goals, evaluation metrics, estimated effort
- **AutoResearch execution** — fire off a deep research run: search → synthesize → write up a mini-survey or proposal draft
- **Firecrawl web scraping** — pull in content from arbitrary URLs (Substack posts, lab pages, job boards, company research blogs)
- **AI search agent** — semantic search over ingested sources + allow manual URL injection

### 3. Memory & Context Layer
- **Long-term memory** — vector store (pgvector) for all ingested papers, summaries, ideas, notes
- **Session context** — maintain what topics the user is currently focused on
- **Knowledge graph** — link papers → concepts → research ideas → supervisors → companies
- **Skill map** — track which technical skills the user has vs. which are required per paper

### 4. Thesis Planning Module
- **Thesis goal specification** — user defines: topic area, industry/academic angle, desired companies, timeline
- **Supervisor alignment** — crawl and track supervisor publication lists (e.g., Tobias Glasmachers at INI.RUB), flag new papers and overlap with user interests
- **Company matcher** — check for companies offering thesis partnerships (Fraunhofer, German Mittelstand tech, etc.)
- **Professor finder** — index ML/AI faculty at RUB and partner universities, match research interests
- **Auto-align** — suggest which supervisor + company combo best fits the user's thesis direction

### 5. Institutional & Industry Tracker
- **HPC publications tracker** — monitor HPC research from RUB and peer universities
- **RUB CompSci tracker** — new publications from RUB CS/ML/AI groups
- **World model tracker** — stay current on SOTA language/world model releases (via HuggingFace, Papers With Code, Anthropic/OpenAI/Google blogs)
- **German industry feed** — track AI adoption news in German automotive, manufacturing, logistics sectors
- **Study programs** — reference RUB ML/AI study programs for course/skill gap analysis

### 6. Dashboard & UI
- **Feed view** — daily digest of new papers, sorted by relevance
- **Research idea board** — Kanban-style: Raw Ideas → Elaborated → In Progress → Done
- **Thesis tracker** — progress toward thesis goal, supervisor messages, company leads
- **Bookmarks** — personal library with search and tagging
- **Settings** — manage topics, sources, supervisor watchlist, notification preferences

---

## Technical Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                          Frontend (Next.js)                         │
│  Dashboard │ Feed │ Idea Board │ Thesis Tracker │ Bookmarks         │
└────────────────────────────┬────────────────────────────────────────┘
                             │ REST / WebSocket
┌────────────────────────────▼────────────────────────────────────────┐
│                        API Layer (FastAPI)                          │
│  /papers  /ideas  /thesis  /search  /bookmarks  /supervisors        │
└──────┬──────────────┬──────────────┬──────────────┬─────────────────┘
       │              │              │              │
┌──────▼──────┐ ┌─────▼──────┐ ┌────▼─────┐ ┌─────▼──────────────────┐
│  Ingestion  │ │ Research   │ │ Thesis   │ │  Institutional         │
│  Agent      │ │ Intelligence│ │ Planner  │ │  Tracker               │
│             │ │ Agent      │ │ Agent    │ │  Agent                 │
│ - ArXiv API │ │            │ │          │ │                        │
│ - Firecrawl │ │ - Idea gen │ │ - Super- │ │ - HPC pubs             │
│ - RSS feeds │ │ - AutoRsch │ │   visor  │ │ - World models         │
│ - Sem.Schol.│ │ - Metrics  │ │ - Company│ │ - German industry      │
└──────┬──────┘ └─────┬──────┘ └────┬─────┘ └─────┬──────────────────┘
       │              │              │              │
┌──────▼──────────────▼──────────────▼──────────────▼─────────────────┐
│                     Claude API (Orchestrator)                       │
│   claude-sonnet-4-6 (reasoning)  │  claude-haiku-4-5 (fast tasks)   │
│   Tool use: search, scrape, embed, summarize, ideate                │
└───────────────────────────────────┬─────────────────────────────────┘
                                    │
┌───────────────────────────────────▼─────────────────────────────────┐
│                        Data Layer                                   │
│  PostgreSQL + pgvector  │  Redis (job queue)  │  S3/MinIO (files)   │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Tech Stack

| Layer | Technology | Rationale |
|---|---|---|
| LLM | Claude API (claude-sonnet-4-6 / claude-haiku-4-5) | Best-in-class reasoning + tool use |
| Backend | Python + FastAPI | Fast async API, great ecosystem for ML/data |
| Frontend | Next.js + Tailwind CSS | SSR, good DX, component ecosystem |
| Database | PostgreSQL + pgvector | Relational + semantic search in one system |
| Task queue | Celery + Redis | Async ingestion and agent runs |
| Web scraping | Firecrawl | Reliable crawl-to-markdown, JS rendering |
| ArXiv | arxiv Python SDK | Native integration |
| Academic search | Semantic Scholar API | Citation graph, related works |
| Containerization | Docker Compose | Local dev + easy cloud deploy |
| Hosting (MVP) | Railway / Fly.io | Low-ops, affordable |

---

## Agent Design

All agents are implemented as **Claude tool-use loops** with access to a shared tool set:

### Shared Tools
- `search_papers(query, sources)` — semantic search over vector store + live ArXiv/SemanticScholar
- `scrape_url(url)` → markdown — via Firecrawl
- `store_memory(content, type, tags)` — write to vector store
- `recall_memory(query, type)` — retrieve from vector store
- `bookmark(paper_id, tags, notes)` — save to user library

### Agent-Specific Tools
**Ingestion Agent**: `fetch_arxiv_feed`, `fetch_rss`, `embed_and_store`

**Research Intelligence Agent**: `generate_ideas`, `elaborate_idea`, `run_autoresearch`, `write_proposal_draft`

**Thesis Planner Agent**: `fetch_supervisor_publications`, `match_companies`, `find_professors`, `score_alignment`

**Institutional Tracker**: `fetch_hpc_publications`, `fetch_model_releases`, `fetch_industry_news`

---

## Data Models

```python
# Core entities (simplified)

Paper(id, arxiv_id, title, authors, abstract, published_at,
      summary, related_works, future_work, skills_required,
      industry_relevance_score, sources, embedding)

ResearchIdea(id, title, description, hypothesis, goals, metrics,
             effort_estimate, source_papers[], status, created_at)

Bookmark(id, paper_id, user_tags, notes, created_at)

Supervisor(id, name, university, lab_url, publications_url,
           research_interests[], last_fetched_at)

Company(id, name, type, thesis_url, research_areas[], location)

ThesisGoal(id, topic, direction, industry_focus, timeline,
           supervisors[], companies[], status)

SkillMap(id, skill_name, have: bool, required_by_papers[])
```

---

## Development Roadmap

### Phase 1 — Core Pipeline (MVP)
- [ ] ArXiv ingestion + Claude summarization
- [ ] pgvector setup + paper embedding
- [ ] Basic FastAPI endpoints: `/papers`, `/bookmarks`
- [ ] Simple Next.js feed UI (list + detail view)
- [ ] Manual bookmark + tag

### Phase 2 — Intelligence Layer
- [ ] Research idea generation from bookmarked papers
- [ ] Idea elaboration (goals, metrics, effort)
- [ ] Firecrawl integration for arbitrary URL scraping
- [ ] Multi-source ingestion (RSS feeds, Semantic Scholar)
- [ ] Skill map extraction from papers

### Phase 3 — Thesis Planner
- [ ] Supervisor publication tracker (starting with Glasmachers @ INI.RUB)
- [ ] Company thesis opportunity scraper (Fraunhofer, etc.)
- [ ] Thesis goal specification UI
- [ ] Alignment scoring between goal ↔ supervisor ↔ company

### Phase 4 — Institutional & Industry Intel
- [ ] HPC publications feed (RUB + peer unis)
- [ ] World model release tracker (Papers With Code / HF)
- [ ] German industry AI news feed
- [ ] RUB ML/AI study program integration

### Phase 5 — AutoResearch & Memory
- [ ] Full AutoResearch loop (search → synthesize → draft)
- [ ] Knowledge graph visualization
- [ ] Memory context across sessions
- [ ] Project Group collaboration features

---

## Key External Integrations

| Service | Purpose | API/Method |
|---|---|---|
| ArXiv | Paper source | `arxiv` Python SDK |
| Semantic Scholar | Citation graph, related works | REST API (free) |
| Firecrawl | Web scraping | REST API |
| Hugging Face Papers | New model papers | RSS + scrape |
| Papers With Code | SOTA tracking | REST API |
| INI.RUB / RUB pages | Supervisor pubs | Firecrawl scrape |
| Fraunhofer | Thesis opportunities | Firecrawl scrape |
| Google Scholar (proxy) | Author citation tracking | scrape via Firecrawl |

---

## Directory Structure

```
claude_auto_research/
├── backend/
│   ├── agents/
│   │   ├── ingestion.py
│   │   ├── research_intelligence.py
│   │   ├── thesis_planner.py
│   │   └── institutional_tracker.py
│   ├── api/
│   │   ├── papers.py
│   │   ├── ideas.py
│   │   ├── thesis.py
│   │   └── bookmarks.py
│   ├── db/
│   │   ├── models.py
│   │   └── migrations/
│   ├── tools/
│   │   ├── arxiv_tool.py
│   │   ├── firecrawl_tool.py
│   │   ├── memory_tool.py
│   │   └── search_tool.py
│   ├── tasks/          # Celery async tasks
│   └── main.py
├── frontend/
│   ├── app/
│   │   ├── feed/
│   │   ├── ideas/
│   │   ├── thesis/
│   │   └── bookmarks/
│   └── components/
├── docker-compose.yml
├── .env.example
└── PLAN.md
```

---

## Open Questions / Decisions

1. **Frontend complexity** — Streamlit for fastest MVP vs. Next.js for production quality. Suggest: Streamlit for Phase 1, migrate to Next.js for Phase 3+.
2. **AutoResearch depth** — integrate an existing framework (e.g., `autoresearch` Python package) or build custom Claude loops?
3. **Memory persistence** — pgvector alone vs. adding a dedicated graph DB (Neo4j) for the knowledge graph in Phase 5.
4. **Notification system** — email digest vs. push notifications vs. in-app only for MVP.
5. **Multi-user vs. single-user** — MVP is single-user (personal tool); auth can be added later.
6. **LLM Wiki integration** — determine if this means a local wiki that the LLM can edit, or a read-only knowledge base the agent queries.
