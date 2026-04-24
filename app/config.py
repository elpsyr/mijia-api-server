from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Mijia API Server"
    app_version: str = "0.1.0"
    data_dir: Path = Path(".mijia-api-data")
    docs_url: str = "/docs"
    openapi_url: str = "/openapi.json"

    model_config = SettingsConfigDict(
        env_prefix="MIJIA_SERVER_",
        env_file=".env",
        env_file_encoding="utf-8",
    )

    @property
    def auth_path(self) -> Path:
        return self.data_dir / "auth.json"

    @property
    def qr_path(self) -> Path:
        return self.data_dir / "qr.png"


settings = Settings()
