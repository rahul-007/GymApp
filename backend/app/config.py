from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    database_url: str
    secret_key: str = Field(min_length=32)
    access_token_minutes: int = 60 * 24

    groq_api_key: str = ""
    groq_text_model: str = "llama-3.3-70b-versatile"
    groq_vision_model: str = "qwen/qwen3.8-27b"

    hf_token: str = ""
    hf_embedding_model: str = "BAAI/bge-small-en-v1.5"

    log_level: str = "INFO"
    log_file: str = "logs/app.log"  # relative to project root; empty disables file logging

    llm_rate_limit_per_minute: int = 20
    ai_enabled: bool = True  # kill switch: set AI_ENABLED=false and restart to turn off every LLM call
    web_search_enabled: bool = True  # set WEB_SEARCH_ENABLED=false to stop sending queries to web search
    tavily_api_key: str = ""  # food macros are looked up with Tavily web search


settings = Settings()

# Must match the output size of hf_embedding_model.
EMBEDDING_DIM = 384
