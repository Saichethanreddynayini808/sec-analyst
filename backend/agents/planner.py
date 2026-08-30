import time
from datetime import datetime
from openai import OpenAI
from backend.config import settings
from backend.graph.state import AgentState

client = OpenAI(api_key=settings.openai_api_key)

CURRENT_YEAR = datetime.now().year

PLANNER_PROMPT = """You are a financial research planner. Given a stock ticker and question,
decide which SEC filings are needed to answer it accurately.

Rules:
- Questions containing words like "grown", "trend", "over time", "change", "compare", "history" 
  ALWAYS need 2-3 years of 10-K filings, never just one
- For questions about current/latest/recent state only: fetch 1 year (most recent 10-K)
- For questions about recent quarterly results: fetch latest 10-Q
- For questions about recent announcements: fetch latest 8-K
- Never fetch more than 3 filings total
- When in doubt about trend questions, prefer fetching more years over fewer

Respond in this exact JSON format:
{
  "filing_types": ["10-K", "10-K", "10-K"],
  "years": [2024, 2023, 2022],
  "reasoning": "one sentence explaining why these documents answer the question"
}"""

def planner_agent(state: AgentState) -> AgentState:
    t0 = time.time()
    print(f"[Planner] Analyzing question: {state['question'][:60]}")

    try:
        response = client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {"role": "system", "content": PLANNER_PROMPT},
                {"role": "user", "content": f"Ticker: {state['ticker']}\nQuestion: {state['question']}"}
            ],
            response_format={"type": "json_object"},
            max_tokens=200,
            temperature=0
        )

        import json
        result = json.loads(response.choices[0].message.content)

        state["filing_types_needed"] = result.get("filing_types", ["10-K"])
        state["years_needed"] = result.get("years", [CURRENT_YEAR - 1])
        state["planning_reasoning"] = result.get("reasoning", "")

        elapsed = time.time() - t0
        state["agent_timings"]["planner"] = elapsed
        print(f"[Planner] Done in {elapsed:.2f}s — {state['filing_types_needed']} {state['years_needed']}")

    except Exception as e:
        state["errors"].append(f"Planner error: {str(e)}")
        state["filing_types_needed"] = ["10-K"]
        state["years_needed"] = [CURRENT_YEAR - 1]
        state["planning_reasoning"] = "Defaulting to latest 10-K due to planning error"
        print(f"[Planner] Error: {e} — using defaults")

    return state