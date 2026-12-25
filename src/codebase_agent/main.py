from langgraph.graph import StateGraph,START,END
from codebase_agent.ingestion.service import ingest_repository
from codebase_agent.parsing.parsing_service import parse_repository
from codebase_agent.vector_store.chroma_store import create_vector_store
from codebase_agent.vector_store.retriever import retrieve_code
from typing import TypedDict,Annotated
from pathlib import Path
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import BaseMessage,HumanMessage
from langgraph.graph.message import add_messages
import uuid

load_dotenv()

llm = ChatGoogleGenerativeAI(
    model = "gemini-3.5-flash-lite",
    temperature=0
)

#state

class WorkflowState(TypedDict):
    
    messages: Annotated[list[BaseMessage],add_messages]
    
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
    
# ingestion node
def ingest_node(state: WorkflowState):
    result = ingest_repository(state["repo_url"])
    
    return{
        "session_id": result["session_id"],
        "repository_path": result["repository_path"],
        "filtered_inventory": result["filtered_inventory"],
        "persist_directory": result["storage_root"]
    }
    
#parser node
def parse_node(state: WorkflowState):
    
    chunks = parse_repository(
        repository_path=Path(state["repository_path"]),
        filtered_inventory=state["filtered_inventory"]
    )
    
    return{
        "chunks": chunks
    }

#generate embeddings and storing in vector database
def vector_store(state: WorkflowState):
    
    create_vector_store(chunks=state["chunks"],
    persist_directory=state["persist_directory"])
    
    return {}

#retriever 
def retrieval_node(state: WorkflowState):
    
    result_chunks = retrieve_code(query=state["question"],
    persist_directory=state["persist_directory"])
    
    return{
        "retrieved_chunks":result_chunks
    }
   
#generating answer    
def answer_node(state: WorkflowState):
    
    question = state["question"]
    chunks = state["retrieved_chunks"]
    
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
        "messages": [result],
        "answer":extract_text(result.content)
    }
    
def route_start(state:WorkflowState)-> str:
    if state.get("persist_directory"):
        return "retrieval"
    return "ingestion"
        
 
 
def build_graph():   

    #defining workflow graph 
    graph = StateGraph(WorkflowState)

    #defining nodes for each function
    graph.add_node("ingestion",ingest_node)
    graph.add_node("parser",parse_node)
    graph.add_node("vector_store",vector_store)
    graph.add_node("retrieval",retrieval_node)
    graph.add_node("answer",answer_node)
    
    #router node
    
    graph.add_conditional_edges(
        START,
        route_start,
        {"ingestion": "ingestion","retrieval": "retrieval"},
    )

    #adding edges between them
    
    graph.add_edge("ingestion","parser")
    graph.add_edge("parser","vector_store")
    graph.add_edge("vector_store","retrieval")
    graph.add_edge("retrieval","answer")
    graph.add_edge("answer",END)
    
    #checkpointer to save the chat history in sqlite 
    checkpointer = MemorySaver()

    #compiling the graph

    return graph.compile(checkpointer=checkpointer)

def threadid_gen() -> str:
    return str(uuid.uuid4())

def get_thread_msg(graph,thread_id:str) -> list:
    config = {"configurable":{"thread_id": thread_id}}
    state = graph.get_state(config)
    return state.values.get("messages",[])

#formatting fixer

def extract_text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            part.get("text", "") if isinstance(part, dict) else str(part)
            for part in content
            if not isinstance(part, dict) or part.get("type") == "text"
        )
    return str(content)



def stream_chat(graph,question:str,repo_url:str,thread_id:str):
    config = {"configurable":{"thread_id": thread_id}}
    
    inputs = {
        "messages": [HumanMessage(content=question)],
        "question": question,
        "repo_url": repo_url,
    }
    
    for msg_chunk, metadata in graph.stream(
        inputs,
        config = config,
        stream_mode="messages",
    ):
        
        if metadata.get("langgraph_node") == "answer" and getattr(msg_chunk,"content",None):
            text = extract_text(msg_chunk.content)
            if text:
                yield text
            






    


