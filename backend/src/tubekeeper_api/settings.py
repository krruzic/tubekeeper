import logging
import logging.config
import os
import sys

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=False, extra="ignore"
    )

    database_path: str = Field(
        default="./data/youtube_indexer.db", description="SQLite database location"
    )

    media_path: str = Field(
        default="./data/media", description="Directory for downloaded videos"
    )

    refresh_interval: int = Field(
        default=360 * 5, description="Seconds between automatic channel refreshes"
    )

    max_comments_per_video: int = Field(
        default=100, description="Limit on comments to index per video"
    )

    max_videos_per_channel: int = Field(
        default=10, description="Maximum number of recent videos to fetch per channel"
    )

    download_quality: str = Field(
        default="bestvideo+bestaudio/best",
        description="yt-dlp format selector for downloads",
    )

    port: int = Field(default=8000, description="Backend server port")

    log_format: str = (
        "%(levelname)s - %(asctime)s - %(name)s - %(module)s - %(message)s"
    )
    jwt_secret: str = Field(default="secret", description="JWT secret")


settings = Settings()


log_level_str = os.environ.get("LOGLEVEL", "DEBUG").upper()
log_levels = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
    "CRITICAL": logging.CRITICAL,
}
log_level = log_levels.get(log_level_str, logging.INFO)
logging.basicConfig(
    stream=sys.stdout,
    level=log_level,
    format=settings.log_format,
    datefmt="%Y-%m-%d %H:%M:%S",
)
