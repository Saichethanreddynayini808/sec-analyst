from typing import TypedDict, Optional


class AgentState(TypedDict):
    # Input
    ticker: str
    question: str
    session_id: str
    query_id: str

    # Planner output
    filing_types_needed: list[str]
    years_needed: list[int]
    planning_reasoning: str

    # Fetcher output
    raw_filings: list[dict]
    filing_metadata: list[dict]

    # Processor output
    chunks: list[str]
    chroma_collection_id: str

    # Analyst output
    retrieved_passages: list[dict]
    retrieval_scores: list[float]

    # Synthesizer output
    answer: str
    citations: list[dict]

    # Evaluator output
    faithfulness_score: float
    answer_relevancy: float
    evaluation_passed: bool
    failure_mode: str        # analyst, fetcher, planner, synthesizer, pass
    retry_instruction: str   # hint passed to retried agent

    # Control
    retry_count: int
    agent_timings: dict
    errors: list[str]
    status: str