from langgraph.graph import StateGraph,START,END
from codebase_agent.ingestion.service import ingest_repository
from codebase_agent.parsing.parsing_service import parse_repository
from codebase_agent.vector_store.chroma_store import create_vector_store
from codebase_agent.vector_store.retriever import retrieve_code
from typing import TypedDict
from pathlib import Path
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI


load_dotenv

llm = ChatGoogleGenerativeAI(
    model = "gemini-2.5-flash",
    temperature=0
)

#state

class WorkflowState(TypedDict):
    
    repo_url:str
    question:str
    
    #ingestion
    session_id:str  
    repository_path:str
    filtered_inventory:list
    
    #parsing
    chunks: list
    
    
    #vector storage
    persist_directory:str
    
    #retrieval
    retrieved_chunks:list
    
    #generation
    answer:str
    

def ingest_node(state: WorkflowState):
    result = ingest_repository(state["repo_url"])
    
    return{
        "session_id": result["session_id"],
        "repository_path": result["repository_path"],
        "filtered_inventory": result["filtered_inventory"],
        "persist_directory": result["storage_root"]
    }
    

def parse_node(state: WorkflowState):
    
    chunks = parse_repository(
        repository_path=Path(state["repository_path"]),
        filtered_inventory=state["filtered_inventory"]
    )
    
    return{
        "chunks": chunks
    }

def vector_store(state: WorkflowState):
    
    create_vector_store(chunks=state["chunks"],
    persist_directory=state["persist_directory"])


def retriever(state: WorkflowState):
    
    result_chunks = retrieve_code(query=state["question"],
    persist_directory=state["persist_directory"])
    
    return{
        "retrieved_chunks":result_chunks
    }
    
def answer_node(state: WorkflowState):
    
    question = state["question"]
    chunks = state["chunks"]
    
    context = "\n\n".join(
        chunk.page_content for chunk in chunks
    )
    
    prompt =  f"""
    You are a codebase assistant.

    Answer the user's question using the provided code context.

    If the answer is not available in the context, say you don't know.
    
    code context:
    {context}
    
    Question:
    {question}
    """
    
    result = llm.invoke(prompt)
    
    return{
        "answer":result
    }
    
    

    


