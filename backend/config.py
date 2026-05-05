"""
PromptMuse Backend Configuration
Loads settings from environment variables / .env file.
"""
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # LLM provider
    llm_provider: str = Field(default="groq", env="LLM_PROVIDER")
    groq_api_key: str = Field(default="", env="GROQ_API_KEY")
    openai_api_key: str = Field(default="", env="OPENAI_API_KEY")
    groq_model: str = Field(default="llama-3.1-8b-instant", env="GROQ_MODEL")
    openai_model: str = Field(default="gpt-4o", env="OPENAI_MODEL")

    # App
    backend_url: str = Field(default="http://localhost:8000", env="BACKEND_URL")
    database_url: str = Field(default="sqlite:///./data/promptmuse.db", env="DATABASE_URL")
    faiss_index_path: str = Field(default="./data/faiss_index", env="FAISS_INDEX_PATH")

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
