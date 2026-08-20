import uuid
from datetime import datetime
from sqlalchemy.orm import Session as DBSession
from backend.db.models import Session, Query, AgentLog


def create_session(db: DBSession, visitor_id: str, ip_address: str = None) -> Session:
    session = Session(visitor_id=visitor_id, ip_address=ip_address)
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def get_session(db: DBSession, session_id: uuid.UUID) -> Session | None:
    return db.query(Session).filter(Session.id == session_id).first()


def increment_query_count(db: DBSession, session_id: uuid.UUID) -> None:
    db.query(Session).filter(Session.id == session_id).update({
        "query_count": Session.query_count + 1,
        "last_active": datetime.utcnow()
    })
    db.commit()


def get_session_query_count(db: DBSession, session_id: uuid.UUID) -> int:
    session = get_session(db, session_id)
    return session.query_count if session else 0


def create_query(
    db: DBSession,
    session_id: uuid.UUID,
    ticker: str,
    question: str,
    filing_type: str = "10-K"
) -> Query:
    query = Query(
        session_id=session_id,
        ticker=ticker.upper(),
        question=question,
        filing_type=filing_type,
        status="processing"
    )
    db.add(query)
    db.commit()
    db.refresh(query)
    return query


def update_query_result(
    db: DBSession,
    query_id: uuid.UUID,
    answer: str,
    faithfulness_score: float,
    answer_relevancy: float,
    chunks_retrieved: int,
    total_time_seconds: float,
    filing_year: int = None
) -> None:
    db.query(Query).filter(Query.id == query_id).update({
        "answer": answer,
        "faithfulness_score": faithfulness_score,
        "answer_relevancy": answer_relevancy,
        "chunks_retrieved": chunks_retrieved,
        "total_time_seconds": total_time_seconds,
        "filing_year": filing_year,
        "status": "completed",
        "completed_at": datetime.utcnow()
    })
    db.commit()


def update_query_status(
    db: DBSession, query_id: uuid.UUID, status: str
) -> None:
    db.query(Query).filter(Query.id == query_id).update({"status": status})
    db.commit()


def create_agent_log(
    db: DBSession,
    query_id: uuid.UUID,
    agent_name: str
) -> AgentLog:
    log = AgentLog(query_id=query_id, agent_name=agent_name, status="running")
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def update_agent_log(
    db: DBSession,
    log_id: uuid.UUID,
    status: str,
    output_summary: str = None,
    execution_time_seconds: float = None,
    error_message: str = None
) -> None:
    db.query(AgentLog).filter(AgentLog.id == log_id).update({
        "status": status,
        "output_summary": output_summary,
        "execution_time_seconds": execution_time_seconds,
        "error_message": error_message
    })
    db.commit()


def get_ip_query_count_today(db: DBSession, ip_address: str) -> int:
    today = datetime.utcnow().date()
    return (
        db.query(Query)
        .join(Session)
        .filter(
            Session.ip_address == ip_address,
            Query.created_at >= today
        )
        .count()
    )