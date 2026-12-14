from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import Optional
import os


class Settings(BaseSettings):
    # App
    app_env: str = "development"
    secret_key: str = "dev-secret-change-in-production"
    database_url: str = "sqlite:///./nhai_dpr.db"
    upload_dir: str = "../data/uploads"
    reports_dir: str = "../data/reports"
    max_upload_size_mb: int = 100

    # LLM
    llm_provider: str = "openai"
    llm_api_key: Optional[str] = None
    llm_model: str = "gpt-4o"
    llm_base_url: Optional[str] = None

    # Azure Document Intelligence
    azure_document_intelligence_endpoint: Optional[str] = None
    azure_document_intelligence_key: Optional[str] = None

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False

    @property
    def azure_di_configured(self) -> bool:
        return bool(
            self.azure_document_intelligence_endpoint
            and self.azure_document_intelligence_key
        )

    @property
    def llm_configured(self) -> bool:
        return bool(self.llm_api_key)

    def ensure_dirs(self):
        os.makedirs(self.upload_dir, exist_ok=True)
        os.makedirs(self.reports_dir, exist_ok=True)


settings = Settings()
settings.ensure_dirs()
