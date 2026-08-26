import time
from openai import OpenAI
from backend.config import settings
from backend.graph.state import AgentState

client = OpenAI(api_key=settings.openai_api_key)

SYNTHESIZER_PROMPT = """You are a financial analyst assistant. Answer the user's question 
based ONLY on the provided SEC filing excerpts. 

Rules:
- Only use information from the provided context
- Be specific — include numbers, percentages, dates when available
- End every claim with a citation like [10-K 2024] or [10-Q Q3 2024]
- If the context doesn't contain enough information, say so clearly
- Write in clear professional prose — no bullet points, no markdown
- Maximum 200 words
- Never invent or extrapolate data not in the context"""

def format_context(passages: list[dict]) -> str:
    parts = []
    for i, p in enumerate(passages[:6]):
        parts.append(
            f"[Source {i+1}: {p['filing_type']} {p['year']}]\n{p['content']}"
        )
    return "\n\n---\n\n".join(parts)

def extract_citations(passages: list[dict]) -> list[dict]:
    seen = set()
    citations = []
    for p in passages:
        key = f"{p['filing_type']}_{p['year']}"
        if key not in seen:
            seen.add(key)
            citations.append({
                "label": f"{p['filing_type']} {p['year']}",
                "date": p.get("date"),
                "url": p.get("url")
            })
    return citations

def synthesizer_agent(state: AgentState) -> AgentState:
    t0 = time.time()
    print(f"[Synthesizer] Generating answer from {len(state['retrieved_passages'])} passages")

    if not state["retrieved_passages"]:
        state["answer"] = (
            "I could not find sufficient information in the SEC filings to answer "
            "this question. Please try a different question or check the ticker symbol."
        )
        state["citations"] = []
        return state

    context = format_context(state["retrieved_passages"])

    response = client.chat.completions.create(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": SYNTHESIZER_PROMPT},
            {"role": "user", "content": f"Question: {state['question']}\n\nContext:\n{context}"}
        ],
        max_tokens=300,
        temperature=0.3
    )

    state["answer"] = response.choices[0].message.content
    state["citations"] = extract_citations(state["retrieved_passages"])

    elapsed = time.time() - t0
    state["agent_timings"]["synthesizer"] = elapsed
    print(f"[Synthesizer] Done in {elapsed:.2f}s")

    return state