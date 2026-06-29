"""Configuration for the Voice Agent application."""
import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # IM LLM Gateway
    im_llm_api_key: str = "sk-DhCg4MmzBWKyFIQweUDjAg"
    im_llm_base_url: str = "https://imllm.intermesh.net/v1"
    
    # Model Configuration
    sop_generation_model: str = "anthropic/claude-sonnet-4"
    conversation_model: str = "google/gemini-2.5-flash"
    
    # ElevenLabs TTS
    elevenlabs_api_key: str = "sk_1031ccc82b2d572501da655db5c1bd4ec3faee2366ac664d"
    elevenlabs_voice_id: str = "amiAXapsDOAiHJqbsAZj"  # Priya (Indian Female)
    
    # Server Configuration
    host: str = "localhost"
    port: int = 8000
    
    class Config:
        env_file = "../.env"  # .env is in parent directory
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "ignore"


# Global settings instance
settings = Settings()
