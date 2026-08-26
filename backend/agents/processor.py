import time
import uuid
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

def chunk_text(text: str, chunk_size: int = 400, overlap: int = 50) -> list[str]:
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunk = " ".join(words[start:end])
        if len(chunk.strip()) > 100:
            chunks.append(chunk)
        start += chunk_size - overlap
    return chunks

def embed_texts(texts: list[str]) -> list[list[float]]:
    response = client.embeddings.create(
        input=texts,
        model="text-embedding-3-small"
    )
    return [item.embedding for item in response.data]

def processor_agent(state: AgentState) -> AgentState:
    t0 = time.time()
    print(f"[Processor] Processing {len(state['raw_filings'])} filings")

    if not state["raw_filings"]:
        state["errors"].append("No filings to process")
        state["chunks"] = []
        return state

    chroma = get_chroma_client()
    collection_id = f"query_{state['query_id'][:8]}_{int(time.time())}"

    try:
        chroma.delete_collection(collection_id)
    except Exception:
        pass

    collection = chroma.create_collection(collection_id)
    state["chroma_collection_id"] = collection_id

    all_chunks = []
    all_ids = []
    all_metadata = []

    for i, (filing_text, meta) in enumerate(
        zip(state["raw_filings"], state["filing_metadata"])
    ):
        chunks = chunk_text(filing_text)
        print(f"[Processor] Filing {i+1}: {len(chunks)} chunks")

        for j, chunk in enumerate(chunks):
            all_chunks.append(chunk)
            all_ids.append(f"filing_{i}_chunk_{j}")
            all_metadata.append({
                "filing_type": meta["filing_type"],
                "year": str(meta["year"]),
                "date": meta["date"],
                "url": meta["url"],
                "chunk_index": j
            })

    print(f"[Processor] Embedding {len(all_chunks)} total chunks...")

    # Embed in batches of 100 to avoid token limits
    batch_size = 100
    all_embeddings = []
    for i in range(0, len(all_chunks), batch_size):
        batch = all_chunks[i:i + batch_size]
        embeddings = embed_texts(batch)
        all_embeddings.extend(embeddings)

    collection.add(
        documents=all_chunks,
        embeddings=all_embeddings,
        ids=all_ids,
        metadatas=all_metadata
    )

    state["chunks"] = all_chunks

    elapsed = time.time() - t0
    state["agent_timings"]["processor"] = elapsed
    print(f"[Processor] Done in {elapsed:.2f}s — {len(all_chunks)} chunks embedded")

    return state