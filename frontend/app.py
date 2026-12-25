from pathlib import Path
import streamlit as st

from codebase_agent.ingestion.service import ingest_repository
from codebase_agent.main import (
    build_graph,
    extract_text,
    get_thread_msg,
    stream_chat,
    threadid_gen,
)
from codebase_agent.parsing.parsing_service import parse_repository
from codebase_agent.vector_store.chroma_store import create_vector_store

# -----------------------------------------------------------------------------
# 1. Page Config & ChatGPT Dark Theme CSS
# -----------------------------------------------------------------------------
st.set_page_config(page_title="UNFOLD", layout="wide", initial_sidebar_state="expanded")

st.markdown(
    """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Syne:wght@800&family=Space+Grotesk:wght@700&display=swap');

    /* Root & Main App Background */
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
        background-color: #000000 !important;
        color: #ececec !important;
    }

    /* Sidebar (Subtle Grayish Contrast) */
    [data-testid="stSidebar"] {
        background-color: #121212 !important;
        border-right: 1px solid #242424 !important;
    }
    [data-testid="stSidebar"] > div:first-child {
        background-color: #121212 !important;
        padding-top: 0.4rem !important;
    }

    /* Dominant Brand Title (Centered, Higher Up, All Caps, Bolder Display Font) */
    .unfold-title {
        font-family: 'Syne', 'Space Grotesk', sans-serif !important;
        font-size: 2.35rem;
        font-weight: 800;
        text-transform: uppercase;
        text-align: center;
        letter-spacing: 0.08em;
        color: #ffffff;
        margin-top: -0.6rem;
        margin-bottom: 1.4rem;
        line-height: 1;
    }

    /* Empty-State Center Title */
    .unfold-hero-title {
        font-family: 'Syne', 'Space Grotesk', sans-serif !important;
        font-size: 3.6rem;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        color: #ffffff;
        line-height: 1.05;
    }

    /* Sidebar Buttons (New Chat & Chat History) */
    [data-testid="stSidebar"] .stButton > button {
        width: 100%;
        text-align: left;
        justify-content: flex-start;
        background-color: transparent;
        color: #e0e0e0;
        border: 1px solid transparent;
        border-radius: 10px;
        padding: 0.55rem 0.75rem;
        font-size: 0.9rem;
        font-weight: 400;
        transition: background-color 0.15s ease;
    }
    [data-testid="stSidebar"] .stButton > button:hover {
        background-color: #1f1f1f;
        border-color: transparent;
        color: #ffffff;
    }
    /* Primary / Active Chat Button */
    [data-testid="stSidebar"] .stButton > button[kind="primary"] {
        background-color: #262626 !important;
        color: #ffffff !important;
        border: 1px solid #353535 !important;
        font-weight: 500;
    }

    /* Bottom-left GitHub link pinned inside the sidebar */
    .sidebar-github-link {
        position: fixed;
        bottom: 1.2rem;
        left: 1.25rem;
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
        color: #9ca3af !important;
        text-decoration: none !important;
        font-size: 0.85rem;
        font-weight: 500;
        transition: color 0.15s ease;
        z-index: 999;
    }
    .sidebar-github-link:hover {
        color: #ffffff !important;
    }
    .sidebar-github-link svg {
        fill: currentColor;
        width: 20px;
        height: 20px;
    }

    /* Text Input (Repo URL) */
    .stTextInput > div > div > input {
        background-color: #212121 !important;
        color: #ececec !important;
        border: 1px solid #2f2f2f !important;
        border-radius: 12px !important;
        padding: 0.65rem 0.9rem !important;
    }
    .stTextInput > div > div > input:focus {
        border-color: #555555 !important;
        box-shadow: none !important;
    }

    /* Apply Button styling in main area */
    .stButton > button {
        border-radius: 12px !important;
        border: 1px solid #353535 !important;
        background-color: #212121 !important;
        color: #ffffff !important;
        padding: 0.55rem 0.9rem !important;
        font-weight: 500;
    }
    .stButton > button:hover {
        background-color: #2f2f2f !important;
        border-color: #555555 !important;
    }

    /* Chat Messages */
    [data-testid="stChatMessage"] {
        background-color: transparent !important;
        padding: 1rem 0 !important;
        border-bottom: 1px solid #141414;
    }
    [data-testid="stChatMessage"] code {
        background-color: #2f2f2f !important;
        color: #ececec !important;
        border-radius: 6px;
        padding: 0.15rem 0.35rem;
    }
    [data-testid="stChatMessage"] pre {
        background-color: #2f2f2f !important;
        border: 1px solid #3c3c3c !important;
        border-radius: 12px !important;
    }

    /* Bottom Chat Input Bar */
    [data-testid="stBottom"] > div {
        background-color: #000000 !important;
    }
    [data-testid="stChatInput"] {
        background-color: #212121 !important;
        border: 1px solid #2f2f2f !important;
        border-radius: 26px !important;
    }
    [data-testid="stChatInput"] textarea {
        color: #ececec !important;
        background-color: transparent !important;
    }
    [data-testid="stChatInput"] button {
        color: #ffffff !important;
        background-color: transparent !important;
    }

    /* Hide Streamlit Footer & Deploy Menu */
    #MainMenu, footer { visibility: hidden; }
</style>
""",
    unsafe_allow_html=True,
)


# -----------------------------------------------------------------------------
# 2. Session State (LangGraph Graph + Thread Metadata)
# -----------------------------------------------------------------------------
def create_new_chat():
    chat_id = threadid_gen()
    st.session_state.chats[chat_id] = {
        "title": "New chat",
        "repo_url": "",
        "ready":False
    }
    st.session_state.active_chat_id = chat_id


# Compile graph ONCE per browser tab so MemorySaver stays alive in RAM
if "graph" not in st.session_state:
    st.session_state.graph = build_graph()

if "chats" not in st.session_state:
    st.session_state.chats = {}
    create_new_chat()

active_chat_id = st.session_state.active_chat_id
active_chat = st.session_state.chats[active_chat_id]


# -----------------------------------------------------------------------------
# 3. Sidebar (Dominant Centered UNFOLD + New Chat + Chat List + GitHub Link)
# -----------------------------------------------------------------------------
with st.sidebar:
    st.markdown('<div class="unfold-title">UNFOLD</div>', unsafe_allow_html=True)

    if st.button("+  New chat", key="new_chat_btn", use_container_width=True):
        create_new_chat()
        st.rerun()

    st.markdown("<div style='height: 0.8rem;'></div>", unsafe_allow_html=True)

    for cid, chat_data in reversed(list(st.session_state.chats.items())):
        is_active = cid == active_chat_id
        if st.button(
            chat_data["title"],
            key=f"chat_{cid}",
            type="primary" if is_active else "secondary",
            use_container_width=True,
        ):
            st.session_state.active_chat_id = cid
            st.rerun()

    st.markdown(
        """
<a href="https://github.com/garvit33/UnFold" target="_blank" class="sidebar-github-link">
    <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M12 0C5.37 0 0 5.37 0 12c0 5.31 3.435 9.795 8.205 11.385.6.105.825-.255.825-.57 0-.285-.015-1.23-.015-2.235-3.015.555-3.795-.735-4.035-1.41-.135-.345-.72-1.41-1.23-1.695-.42-.225-1.02-.78-.015-.795.945-.015 1.62.87 1.845 1.23 1.08 1.815 2.805 1.305 3.495.99.105-.78.42-1.305.765-1.605-2.67-.3-5.46-1.335-5.46-5.925 0-1.305.465-2.385 1.23-3.225-.12-.3-.54-1.53.12-3.18 0 0 1.005-.315 3.3 1.23.96-.27 1.98-.405 3-.405s2.04.135 3 .405c2.295-1.56 3.3-1.23 3.3-1.23.66 1.65.24 2.88.12 3.18.765.84 1.23 1.905 1.23 3.225 0 4.605-2.805 5.625-5.475 5.925.435.375.81 1.095.81 2.22 0 1.605-.015 2.895-.015 3.3 0 .315.225.69.825.57A12.02 12.02 0 0024 12c0-6.63-5.37-12-12-12z"/>
    </svg>
    <span>GitHub</span>
</a>
""",
        unsafe_allow_html=True,
    )


# -----------------------------------------------------------------------------
# 4. Main Chat Area (Repo URL + Apply Progress Bar + History + Streaming)
# -----------------------------------------------------------------------------
col_url, col_btn = st.columns([5, 1])

with col_url:
    repo_url = st.text_input(
        "Repository URL",
        value=active_chat["repo_url"],
        placeholder="https://github.com/username/repository",
        key=f"repo_input_{active_chat_id}",
        label_visibility="collapsed",
    )
    active_chat["repo_url"] = repo_url.strip()

with col_btn:
    apply_clicked = st.button("Apply", key=f"apply_{active_chat_id}", use_container_width=True)

if apply_clicked:
    if not active_chat["repo_url"]:
        st.warning("Enter a repository URL first.")
    else:
        progress_bar = st.progress(0, text="Starting repository ingestion...")
        status_text = st.empty()

        try:
            # 1. Ingestion (0% -> 35%)
            status_text.caption("Step 1/3: Cloning & scanning repository...")
            ing = ingest_repository(active_chat["repo_url"])
            progress_bar.progress(35, text="Ingestion complete. Parsing files...")

            # 2. Parsing (35% -> 70%)
            status_text.caption("Step 2/3: Parsing code chunks...")
            chunks = parse_repository(
                repository_path=Path(ing["repository_path"]),
                filtered_inventory=ing["filtered_inventory"],
            )
            progress_bar.progress(70, text="Parsing complete. Building vector store...")

            # 3. Vector Store (70% -> 100%)
            status_text.caption("Step 3/3: Creating embeddings & Chroma vector store...")
            create_vector_store(chunks=chunks, persist_directory=ing["storage_root"])
            progress_bar.progress(100, text="Repository ready!")

            # Save directly into LangGraph thread state so route_start skips re-ingesting
            config = {"configurable": {"thread_id": active_chat_id}}
            st.session_state.graph.update_state(
                config,
                {
                    "repo_url": active_chat["repo_url"],
                    "session_id": ing["session_id"],
                    "repository_path": ing["repository_path"],
                    "filtered_inventory": ing["filtered_inventory"],
                    "chunks": chunks,
                    "persist_directory": ing["storage_root"],
                },
            )
            active_chat["ready"] = True 
            status_text.success("Repository indexed and ready for questions.")
        except Exception as e:
            progress_bar.empty()
            status_text.error(f"Failed to index repository: {e}")

# Pull message history directly from LangGraph persistence
messages = get_thread_msg(st.session_state.graph, active_chat_id)

if not messages:
    st.markdown(
        """
<div style="margin-top: 12vh; text-align: center;">
    <div class="unfold-hero-title">UNFOLD</div>
    <div style="color: #8e8e8e; margin-top: 0.6rem;">Enter a repository URL above, click Apply, and ask a question.</div>
</div>
""",
        unsafe_allow_html=True,
    )
else:
    for msg in messages:
        role = "user" if msg.type == "human" else "assistant"
        with st.chat_message(role):
            st.markdown(extract_text(msg.content))

# Handle new question with live token streaming
if prompt := st.chat_input("Ask about this repository..."):
    if not active_chat["repo_url"]:
        st.warning("Enter a repository URL first.")
    else:
        if active_chat["title"] == "New chat":
            active_chat["title"] = prompt[:28] + ("..." if len(prompt) > 28 else "")

        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            st.write_stream(
                stream_chat(
                    graph=st.session_state.graph,
                    question=prompt,
                    repo_url=active_chat["repo_url"],
                    thread_id=active_chat_id,
                )
            )

        st.rerun()