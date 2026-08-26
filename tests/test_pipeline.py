import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from backend.graph.pipeline import pipeline
from backend.graph.state import AgentState


def test_pipeline(ticker: str = "NVDA", question: str = "What are the main risk factors?"):
    initial_state: AgentState = {
        "ticker": ticker,
        "question": question,
        "session_id": "test-session",
        "query_id": "test-query-123",
        "filing_types_needed": [],
        "years_needed": [],
        "planning_reasoning": "",
        "raw_filings": [],
        "filing_metadata": [],
        "chunks": [],
        "chroma_collection_id": "",
        "retrieved_passages": [],
        "retrieval_scores": [],
        "answer": "",
        "citations": [],
        "faithfulness_score": 0.0,
        "answer_relevancy": 0.0,
        "evaluation_passed": False,
        "failure_mode": "",
        "retry_instruction": "",
        "retry_count": 0,
        "agent_timings": {},
        "errors": [],
        "status": "processing"
    }

    print(f"\n{'='*50}")
    print(f"Testing pipeline: {ticker} — {question}")
    print(f"{'='*50}\n")

    result = pipeline.invoke(initial_state)

    print(f"\n{'='*50}")
    print("RESULTS")
    print(f"{'='*50}")
    print(f"Answer:\n{result['answer']}\n")
    print(f"Faithfulness:    {result['faithfulness_score']:.2f}")
    print(f"Relevancy:       {result['answer_relevancy']:.2f}")
    print(f"Retries:         {result['retry_count']}")
    print(f"Failure mode:    {result['failure_mode']}")
    print(f"Citations:       {result['citations']}")
    print(f"Errors:          {result['errors']}")
    print(f"\nTimings:")
    for agent, seconds in result['agent_timings'].items():
        print(f"  {agent}: {seconds:.2f}s")
    total = sum(result['agent_timings'].values())
    print(f"  TOTAL: {total:.2f}s")


if __name__ == "__main__":
    ticker = sys.argv[1] if len(sys.argv) > 1 else "NVDA"
    question = sys.argv[2] if len(sys.argv) > 2 else "What are the main risk factors?"
    test_pipeline(ticker, question)