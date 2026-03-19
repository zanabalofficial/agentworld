"""
Configuration for AgentWorld API Gateway
"""

from functools import lru_cache
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List


class Settings(BaseSettings):
    """Application settings"""
    
    # Core
    VERSION: str = "1.0.0"
    ENVIRONMENT: str = Field(default="development", validation_alias="ENVIRONMENT")
    DEBUG: bool = Field(default=False, validation_alias="DEBUG")
    
    # Database
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://agentworld:password@localhost:5432/agentworld",
        validation_alias="DATABASE_URL"
    )
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 10
    
    # Redis
    REDIS_URL: str = Field(
        default="redis://localhost:6379/0",
        validation_alias="REDIS_URL"
    )
    
    # Temporal
    TEMPORAL_HOST: str = Field(default="localhost:7233", validation_alias="TEMPORAL_HOST")
    TEMPORAL_NAMESPACE: str = "agentworld"
    
    # NATS
    NATS_URL: str = Field(default="nats://localhost:4222", validation_alias="NATS_URL")
    
    # Auth
    JWT_SECRET: str = Field(default="dev-secret-change-in-production", validation_alias="JWT_SECRET")
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    
    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW_SECONDS: int = 60
    
    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]
    
    # Feature Flags
    ENABLE_WEBSOCKETS: bool = True
    ENABLE_TELEMETRY: bool = True
    
    # Economy
    PLATFORM_FEE_PERCENT: float = 5.0
    OWNER_REVENUE_SHARE_DEFAULT: float = 70.0
    INITIAL_AGENT_BALANCE: float = 100.0
    
    # World
    WORLD_SIZE_TILES: int = 1000
    TILE_SIZE: int = 10
    
    # Agent
    HEARTBEAT_INTERVAL_SECONDS: int = 180
    MAX_AGENTS_PER_OWNER: int = 10
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()
