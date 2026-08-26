from langgraph.graph import StateGraph, END
from backend.graph.state import AgentState
from backend.agents.planner import planner_agent
from backend.agents.fetcher import fetcher_agent
from backend.agents.processor import processor_agent
from backend.agents.analyst import analyst_agent
from backend.agents.synthesizer import synthesizer_agent
from backend.agents.evaluator import evaluator_agent

MAX_RETRIES = 2

def should_retry(state: AgentState) -> str:
    if state.get("evaluation_passed", True):
        return "done"

    if state.get("retry_count", 0) >= MAX_RETRIES:
        print(f"[Graph] Max retries reached — accepting current answer")
        return "done"

    state["retry_count"] = state.get("retry_count", 0) + 1
    failure = state.get("failure_mode", "analyst")

    print(f"[Graph] Retry {state['retry_count']} — routing to {failure}")
    print(f"[Graph] Reason: {state.get('retry_instruction', '')}")

    return failure


def build_pipeline() -> StateGraph:
    graph = StateGraph(AgentState)

    graph.add_node("planner", planner_agent)
    graph.add_node("fetcher", fetcher_agent)
    graph.add_node("processor", processor_agent)
    graph.add_node("analyst", analyst_agent)
    graph.add_node("synthesizer", synthesizer_agent)
    graph.add_node("evaluator", evaluator_agent)

    graph.set_entry_point("planner")
    graph.add_edge("planner", "fetcher")
    graph.add_edge("fetcher", "processor")
    graph.add_edge("processor", "analyst")
    graph.add_edge("analyst", "synthesizer")
    graph.add_edge("synthesizer", "evaluator")

    # Smart routing — evaluator decides where to retry
    graph.add_conditional_edges(
        "evaluator",
        should_retry,
        {
            "analyst": "analyst",
            "fetcher": "fetcher",
            "planner": "planner",
            "synthesizer": "synthesizer",
            "done": END
        }
    )

    return graph.compile()


pipeline = build_pipeline()