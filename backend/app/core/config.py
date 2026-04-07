from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Application
    APP_NAME: str = "ARIA v2"
    VERSION: str = "1.0.0"
    DEBUG: bool = True
    ENVIRONMENT: str = "development"
    
    # Database
    DATABASE_URL: str = "postgresql://postgres:sagar@postgres:5432/rig_system_dev"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "sagar"
    POSTGRES_DB: str = "rig_system_dev"
    
    # Security
    SECRET_KEY: str = "dev-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    
    # Redis
    REDIS_URL: str = "redis://redis:6379/0"
    
    # Ollama (on HOST PC)
    OLLAMA_BASE_URL: str = "http://host.docker.internal:11434"
    OLLAMA_MODEL: str = "llama3:8b"
    
    # Paths
    CHROMADB_PATH: str = "/app/data/chromadb"
    KNOWLEDGE_BASE_PATH: str = "/app/data/knowledge_base/rig_fault_logs.xlsx"
    
    # Embedding model
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    
    class Config:
        env_file = ".env"
        env_file_encoding = 'utf-8'
        case_sensitive = True


# Global settings instance
settings = Settings()
