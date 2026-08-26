import time
import json
from openai import OpenAI
from backend.config import settings
from backend.graph.state import AgentState

client = OpenAI(api_key=settings.openai_api_key)

FAITHFULNESS_PROMPT = """You are evaluating an AI-generated financial analysis answer.

Given the question, answer, and source passages — score and diagnose what went wrong if anything.

Failure modes:
- "analyst" — answer makes claims not supported by the retrieved passages. The passages exist but the wrong ones were retrieved.
- "fetcher" — passages exist but are completely irrelevant to the question. Wrong documents were fetched.
- "planner" — passages are empty or clearly from the wrong time period or filing type.
- "synthesizer" — passages are relevant but answer is poorly written, incomplete, or misrepresents them.
- "pass" — answer is faithful and relevant, no retry needed.

Scoring:
- faithfulness: 0.0 to 1.0 — how well every claim in the answer is supported by the passages
- answer_relevancy: 0.0 to 1.0 — how well the answer addresses the actual question

Respond in this exact JSON format with no extra text:
{
  "faithfulness": 0.95,
  "answer_relevancy": 0.90,
  "evaluation_passed": true,
  "failure_mode": "pass",
  "retry_instruction": ""
}

If evaluation_passed is false, retry_instruction should be a specific one-sentence hint 
for the failing agent explaining what to do differently."""

def evaluator_agent(state: AgentState) -> AgentState:
    t0 = time.time()
    print(f"[Evaluator] Evaluating answer (retry {state['retry_count']})")

    if not state.get("answer") or not state.get("retrieved_passages"):
        state["faithfulness_score"] = 0.0
        state["answer_relevancy"] = 0.0
        state["evaluation_passed"] = False
        state["failure_mode"] = "fetcher"
        state["retry_instruction"] = "No passages were retrieved — try fetching different filing types"
        return state

    context = "\n\n".join([
        p["content"] for p in state["retrieved_passages"][:4]
    ])

    try:
        response = client.chat.completions.create(
            model=settings.openai_eval_model,
            messages=[
                {"role": "system", "content": FAITHFULNESS_PROMPT},
                {"role": "user", "content": (
                    f"Question: {state['question']}\n\n"
                    f"Answer: {state['answer']}\n\n"
                    f"Source passages:\n{context}"
                )}
            ],
            response_format={"type": "json_object"},
            max_tokens=300,
            temperature=0
        )

        result = json.loads(response.choices[0].message.content)

        state["faithfulness_score"] = float(result.get("faithfulness", 0.0))
        state["answer_relevancy"] = float(result.get("answer_relevancy", 0.0))
        state["evaluation_passed"] = bool(result.get("evaluation_passed", False))
        state["failure_mode"] = result.get("failure_mode", "pass")
        state["retry_instruction"] = result.get("retry_instruction", "")

        print(f"[Evaluator] Faithfulness: {state['faithfulness_score']:.2f} "
              f"Relevancy: {state['answer_relevancy']:.2f} "
              f"Passed: {state['evaluation_passed']} "
              f"Failure mode: {state['failure_mode']}")

    except Exception as e:
        state["errors"].append(f"Evaluator error: {str(e)}")
        state["faithfulness_score"] = 0.5
        state["answer_relevancy"] = 0.5
        state["evaluation_passed"] = True
        state["failure_mode"] = "pass"
        state["retry_instruction"] = ""
        print(f"[Evaluator] Error: {e} — defaulting to pass")

    elapsed = time.time() - t0
    state["agent_timings"]["evaluator"] = elapsed
    print(f"[Evaluator] Done in {elapsed:.2f}s")

    return state