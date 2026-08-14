from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    openai_api_key: str
    openai_model: str = "gpt-4o-mini"
    openai_eval_model: str = "gpt-4o"

    postgres_user: str = "secanalyst"
    postgres_password: str = "changeme"
    postgres_db: str = "secanalyst_db"
    postgres_host: str = "postgres"
    postgres_port: int = 5432

    redis_host: str = "redis"
    redis_port: int = 6379
    redis_ttl_seconds: int = 86400

    chroma_host: str = "chromadb"
    chroma_port: int = 8001

    app_env: str = "development"
    max_queries_per_session: int = 5
    max_queries_per_ip_per_day: int = 20

    class Config:
        env_file = ".env"

settings = Settings()