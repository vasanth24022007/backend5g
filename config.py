"""
Application configuration.
"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """App settings (env vars optional for local run)."""
    host: str = "0.0.0.0"
    port: int = 8000
    # Simulator: patients and ambulances count
    num_patients: int = 4
    num_ambulances: int = 4
    # Broadcast interval in seconds
    broadcast_interval: float = 1.0

    class Config:
        env_prefix = "APP_"
        env_file = ".env"


settings = Settings()
