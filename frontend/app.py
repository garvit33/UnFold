import uuid
import streamlit as st

# -----------------------------------------------------------------------------
# 1. LangGraph Integration Hook
# -----------------------------------------------------------------------------
# Pass your compiled LangGraph app into `invoke_langgraph`, or import it here:
# from your_module import graph
# -----------------------------------------------------------------------------
def invoke_langgraph(chat_id: str, repo_url: str, messages: list, question: str) -> str:
    """
    Replace the body of this function with your compiled LangGraph invocation.
    """
    # Example LangGraph usage:
    # result = graph.invoke(
    #     {"repo_url": repo_url, "messages": messages, "question": question},
    #     config={"configurable": {"thread_id": chat_id}},
    # )
    # return result.get("answer", "")

    return f"LangGraph placeholder response for `{repo_url}`:\n\nYou asked: *{question}*"


# -----------------------------------------------------------------------------
# 2. Page Config & ChatGPT Dark Theme CSS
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
# 3. Session State (Multiple Chats)
# -----------------------------------------------------------------------------
def create_new_chat():
    chat_id = str(uuid.uuid4())
    st.session_state.chats[chat_id] = {
        "title": "New chat",
        "repo_url": "",
        "messages": [],
    }
    st.session_state.active_chat_id = chat_id


if "chats" not in st.session_state:
    st.session_state.chats = {}
    create_new_chat()

active_chat_id = st.session_state.active_chat_id
active_chat = st.session_state.chats[active_chat_id]


# -----------------------------------------------------------------------------
# 4. Sidebar (Dominant Centered UNFOLD + New Chat + Chat List)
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


# -----------------------------------------------------------------------------
# 5. Main Chat Area (Repo URL + Messages + Prompt Input)
# -----------------------------------------------------------------------------
repo_url = st.text_input(
    "Repository URL",
    value=active_chat["repo_url"],
    placeholder="https://github.com/username/repository",
    key=f"repo_input_{active_chat_id}",
    label_visibility="collapsed",
)
active_chat["repo_url"] = repo_url.strip()

if not active_chat["messages"]:
    st.markdown(
        """
        <div style="margin-top: 12vh; text-align: center;">
            <div class="unfold-hero-title">UNFOLD</div>
            <div style="color: #8e8e8e; margin-top: 0.6rem;">Enter a repository URL above and ask a question.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    for msg in active_chat["messages"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

if prompt := st.chat_input("Ask about this repository..."):
    if not active_chat["repo_url"]:
        st.warning("Enter a repository URL first.")
    else:
        if active_chat["title"] == "New chat":
            active_chat["title"] = prompt[:28] + ("..." if len(prompt) > 28 else "")

        active_chat["messages"].append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner(""):
                response = invoke_langgraph(
                    chat_id=active_chat_id,
                    repo_url=active_chat["repo_url"],
                    messages=active_chat["messages"],
                    question=prompt,
                )
            st.markdown(response)

        active_chat["messages"].append({"role": "assistant", "content": response})
        st.rerun()