# UNFOLD

An AI-powered codebase assistant built with **LangGraph**, **ChromaDB**, **Gemini**, and **Streamlit**. Paste any GitHub repository URL, index its code, and ask questions with real-time token streaming and isolated multi-chat threads.

---

## Screenshots

### Home & Repository Input
![UNFOLD Home Screen](assets/home.png)
*Clean dark-mode interface with multi-chat sidebar, repository URL input, and validation before indexing.*

### Live Chat & Code Retrieval
![UNFOLD Chat Demo](assets/chat.png)
*Streaming codebase answers with syntax-highlighted snippets and persistent conversation threads.*

---

## Features

- **LangGraph Workflow Orchestration:** Modular graph separating ingestion, parsing, vector storage, retrieval, and answer generation.
- **In-Memory Persistence (`MemorySaver`):** Maintains conversation history and indexed repository state per browser session in RAM—no leftover database files in the project folder.
- **Multi-Chat Threads (`thread_id`):** Create and switch between multiple independent chats in the sidebar, each isolated by its own LangGraph `thread_id`.
- **Smart Conditional Routing:** Skips re-cloning, re-parsing, and re-embedding on follow-up questions once a repository is already indexed for that thread.
- **Live Token Streaming:** Streams responses token-by-token from the `answer` node directly into Streamlit using `graph.stream(..., stream_mode="messages")`.
- **Step-by-Step Indexing Progress:** Visual 3-stage progress bar (Ingestion → Parsing → Vector Store) when clicking **Apply**.

---

## Architecture & Workflow

```text
START
  │
  ▼ (route_start: checks if persist_directory exists in thread state)
  ├── [New repo] ──► ingestion ──► parser ──► vector_store ──► retrieval ──► answer ──► END
  └── [Indexed]  ────────────────────────────────────────────► retrieval ──► answer ──► END
```

### Step-by-Step Pipeline

1. **Ingestion (`ingest_node`):** Clones the target GitHub repository into a temporary directory, filters relevant source files, and records the `session_id`, `repository_path`, `filtered_inventory`, and `persist_directory`.
2. **Parsing (`parse_node`):** Reads the filtered files and splits them into structured code chunks.
3. **Vector Storage (`vector_store`):** Generates embeddings for the code chunks and stores them in **ChromaDB** under the session's `persist_directory`.
4. **Retrieval (`retrieval_node`):** Queries ChromaDB with the user's question to fetch the most relevant code snippets (`retrieved_chunks`).
5. **Generation (`answer_node`):** Builds a grounded prompt using only the retrieved code context, invokes **Gemini**, appends the response to LangGraph's `messages` state, and streams tokens to the UI.

---

[![Architecture diagram of garvit33/unfold](https://gitdiagram.com/garvit33/unfold/diagram.png)](https://gitdiagram.com/garvit33/unfold?utm_source=readme&utm_medium=picture)

## Tech Stack

- **Orchestration:** LangGraph (`StateGraph`, `MemorySaver`, conditional edges, streaming)
- **LLM:** Google Gemini (`langchain-google-genai` — `gemini-3.5-flash-lite`)
- **Vector Store:** ChromaDB
- **Frontend:** Streamlit (custom dark theme)
- **Language:** Python

---

## Project Structure

```text
UnFold/
├── frontend/
│   └── app.py                  # Streamlit UI, sidebar threads, progress bar & streaming
├── src/
│   └── codebase_agent/
│       ├── main.py             # WorkflowState, LangGraph nodes, routing & stream helpers
│       ├── ingestion/
│       │   └── service.py      # Repository cloning & file filtering
│       ├── parsing/
│       │   └── parsing_service.py  # Code chunking
│       └── vector_store/
│           ├── chroma_store.py # Embedding generation & Chroma persistence
│           └── retriever.py    # Similarity search retriever
├── assets/                     # README screenshots
│   ├── home.png
│   └── chat.png
├── .env                        # API keys (not committed)
└── README.md
```

---

## Getting Started

### 1. Clone the repository
```bash
git clone [https://github.com/garvit33/UnFold.git](https://github.com/garvit33/UnFold.git)
cd UnFold
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure environment variables
Create a `.env` file in the root directory and add your Google Gemini API key:
```env
GOOGLE_API_KEY=your_gemini_api_key_here
```

### 4. Run the app
```bash
streamlit run frontend/app.py
```

---

## Usage

1. Paste a public GitHub repository URL into the top input bar.
2. Click **Apply** and wait for the 3-step progress bar (Ingestion → Parsing → Vector Store) to complete.
3. Ask questions about the codebase in the chat input at the bottom.
4. Click **+ New chat** in the sidebar to start another isolated conversation thread.

---

## Author

**Garvit Joshi** — [GitHub](https://github.com/garvit33)