"""
Claude Auto Research — Streamlit frontend
Run: streamlit run frontend/app.py
"""

import requests
import streamlit as st

API = "http://localhost:8000"

st.set_page_config(
    page_title="Auto Research",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Helpers ───────────────────────────────────────────────────────────────────

def api_get(path: str, params: dict = None):
    try:
        r = requests.get(f"{API}{path}", params=params, timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.error(f"API error: {e}")
        return None


def api_post(path: str, body: dict = None):
    try:
        r = requests.post(f"{API}{path}", json=body or {}, timeout=120)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.error(f"API error: {e}")
        return None


def fmt_authors(authors: list) -> str:
    if not authors:
        return "Unknown"
    if len(authors) <= 3:
        return ", ".join(authors)
    return ", ".join(authors[:3]) + " et al."


def fmt_date(dt_str: str) -> str:
    if not dt_str:
        return ""
    return dt_str[:10]


# ── Sidebar ───────────────────────────────────────────────────────────────────

with st.sidebar:
    st.title("🔬 Auto Research")
    st.caption("ArXiv paper intelligence")

    st.divider()
    st.subheader("Fetch Papers")

    topic_input = st.text_input(
        "Topic / Keywords",
        placeholder="e.g. graph neural networks HPC",
        key="topic_input",
    )
    col_a, col_b = st.columns(2)
    with col_a:
        max_results = st.number_input("Max results", min_value=1, max_value=50, value=10)
    with col_b:
        summarize = st.checkbox("AI summary", value=True)

    if st.button("Fetch", type="primary", use_container_width=True):
        if not topic_input.strip():
            st.warning("Enter a topic first.")
        else:
            with st.spinner(f"Fetching '{topic_input}'…"):
                result = api_post(
                    "/papers/fetch",
                    {"topic": topic_input.strip(), "max_results": int(max_results), "summarize": summarize},
                )
            if result:
                st.success(f"Fetched {result['fetched']} papers!")
                st.rerun()

    st.divider()
    st.subheader("Filter")

    topics_data = api_get("/topics") or []
    selected_topic = st.selectbox("Topic", ["All"] + topics_data)
    bookmarked_only = st.checkbox("Bookmarked only")

    st.divider()
    st.caption("Phase 1 MVP · OpenRouter free models")


# ── Paper card ────────────────────────────────────────────────────────────────

def render_paper(paper: dict, show_notes: bool = False):
    pid = paper["id"]

    with st.container(border=True):
        c1, c2 = st.columns([9, 1])
        with c1:
            arxiv_url = paper.get("arxiv_url") or f"https://arxiv.org/abs/{pid}"
            st.markdown(f"**[{paper['title']}]({arxiv_url})**")
        with c2:
            icon = "★" if paper.get("bookmarked") else "☆"
            if st.button(icon, key=f"bm_{pid}", help="Toggle bookmark"):
                api_post(f"/papers/{pid}/bookmark", {"bookmarked": not paper.get("bookmarked")})
                st.rerun()

        meta_parts = []
        authors_str = fmt_authors(paper.get("authors", []))
        meta_parts.append(f"👥 {authors_str}")
        if paper.get("published_at"):
            meta_parts.append(f"📅 {fmt_date(paper['published_at'])}")
        if paper.get("topics"):
            meta_parts.append("🏷️ " + " · ".join(paper["topics"]))
        st.caption("  |  ".join(meta_parts))

        if paper.get("summary"):
            st.info(f"**TL;DR** — {paper['summary']}")
        else:
            with st.expander("Abstract"):
                st.write(paper.get("abstract", ""))

        has_extras = paper.get("future_work") or paper.get("related_works") or paper.get("industry_relevance")
        if has_extras:
            with st.expander("Details"):
                if paper.get("future_work"):
                    st.success(f"**Future Work** — {paper['future_work']}")
                if paper.get("related_works"):
                    st.warning(f"**Related Works** — {paper['related_works']}")
                if paper.get("industry_relevance"):
                    st.markdown(f"**Industry Relevance** — {paper['industry_relevance']}")

        if paper.get("skills_required"):
            tags_md = " ".join(f"`{s}`" for s in paper["skills_required"])
            st.markdown(f"**Skills:** {tags_md}")

        if show_notes:
            with st.expander("Notes & Tags"):
                current_notes = paper.get("user_notes", "") or ""
                current_tags = ", ".join(paper.get("user_tags", []) or [])
                new_notes = st.text_area("Notes", value=current_notes, key=f"notes_{pid}")
                new_tags_str = st.text_input("Tags (comma-separated)", value=current_tags, key=f"tags_{pid}")
                if st.button("Save", key=f"save_{pid}"):
                    tags = [t.strip() for t in new_tags_str.split(",") if t.strip()]
                    api_post(f"/papers/{pid}/notes", {"notes": new_notes, "tags": tags})
                    st.success("Saved!")

        if paper.get("pdf_url"):
            st.markdown(f"[PDF]({paper['pdf_url']})")


# ── Main tabs ─────────────────────────────────────────────────────────────────

tab_feed, tab_bookmarks = st.tabs(["📄 Feed", "🔖 Bookmarks"])

with tab_feed:
    params = {}
    if selected_topic != "All":
        params["topic"] = selected_topic
    if bookmarked_only:
        params["bookmarked"] = True

    papers = api_get("/papers", params=params) or []

    if not papers:
        st.info("No papers yet. Use the sidebar to fetch papers on a topic.")
    else:
        st.markdown(f"**{len(papers)} paper{'s' if len(papers) != 1 else ''}**")
        for p in papers:
            render_paper(p, show_notes=True)

with tab_bookmarks:
    bookmarks = api_get("/bookmarks") or []

    if not bookmarks:
        st.info("No bookmarks yet. Click ☆ on any paper to save it.")
    else:
        st.markdown(f"**{len(bookmarks)} bookmarked paper{'s' if len(bookmarks) != 1 else ''}**")
        for p in bookmarks:
            render_paper(p, show_notes=True)
