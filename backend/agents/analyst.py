import time
import chromadb
from openai import OpenAI
from backend.config import settings
from backend.graph.state import AgentState

client = OpenAI(api_key=settings.openai_api_key)

def get_chroma_client():
    return chromadb.HttpClient(
        host=settings.chroma_host,
        port=settings.chroma_port
    )

def embed_query(question: str) -> list[float]:
    response = client.embeddings.create(
        input=question,
        model="text-embedding-3-small"
    )
    return response.data[0].embedding

def analyst_agent(state: AgentState) -> AgentState:
    t0 = time.time()
    print(f"[Analyst] Searching for relevant passages (attempt {state['retry_count'] + 1})")

    if not state.get("chroma_collection_id"):
        state["errors"].append("No ChromaDB collection available")
        state["retrieved_passages"] = []
        return state

    try:
        chroma = get_chroma_client()
        collection = chroma.get_collection(state["chroma_collection_id"])

        query_embedding = embed_query(state["question"])

        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=min(8, collection.count()),
            include=["documents", "metadatas", "distances"]
        )

        passages = []
        for doc, meta, dist in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0]
        ):
            passages.append({
                "content": doc,
                "filing_type": meta.get("filing_type"),
                "year": meta.get("year"),
                "date": meta.get("date"),
                "url": meta.get("url"),
                "relevance_score": round(1 - dist, 3)
            })

        passages.sort(key=lambda x: x["relevance_score"], reverse=True)
        state["retrieved_passages"] = passages
        state["retrieval_scores"] = [p["relevance_score"] for p in passages]

        elapsed = time.time() - t0
        state["agent_timings"]["analyst"] = elapsed
        print(f"[Analyst] Done in {elapsed:.2f}s — {len(passages)} passages retrieved")

    except Exception as e:
        state["errors"].append(f"Analyst error: {str(e)}")
        state["retrieved_passages"] = []
        print(f"[Analyst] Error: {e}")

    return state