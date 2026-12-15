"""Environment-backed application configuration."""
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "Companion OS"
    environment: str = "development"
    database_url: str = "sqlite:///./companion_os.db"
    api_token: str = ""
    principal_token_secret: str = ""
    principal_token_ttl_seconds: int = 86400
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173"
    trusted_hosts: str = "localhost,127.0.0.1"
    scheduler_enabled: bool = True
    scheduler_interval_seconds: int = 60
    max_request_bytes: int = 1048576
    max_upload_bytes: int = 12582912
    max_media_upload_bytes: int = 268435456
    rate_limit_requests: int = 120
    rate_limit_window_seconds: int = 60
    github_client_id: str = ""
    github_client_secret: str = ""
    github_redirect_uri: str = "http://127.0.0.1:8000/api/v1/integrations/github/callback"
    github_success_url: str = "http://localhost:5173/?integration=github-connected"
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://127.0.0.1:8000/api/v1/integrations/google/callback"
    linkedin_client_id: str = ""
    linkedin_client_secret: str = ""
    linkedin_redirect_uri: str = "http://127.0.0.1:8000/api/v1/integrations/linkedin/callback"
    linkedin_api_version: str = "202503"
    meta_client_id: str = ""
    meta_client_secret: str = ""
    meta_redirect_uri: str = "http://127.0.0.1:8000/api/v1/integrations/meta/callback"
    meta_graph_version: str = "v22.0"
    social_success_url: str = "http://localhost:5173/?integration=social-connected"
    oauth_state_secret: str = ""
    token_encryption_key: str = ""
    ai_api_key: str = ""
    ai_base_url: str = "https://api.openai.com/v1"
    ai_model: str = ""
    ai_transcription_model: str = "whisper-1"
    academy_reviewer_ids: str = ""
    tesseract_cmd: str = ""
    tesseract_lang: str = "eng"
    razorpay_key_id: str = ""
    razorpay_key_secret: str = ""
    razorpay_webhook_secret: str = ""
    guest_trial_ttl_seconds: int = 7200
    guest_trial_retention_days: int = 7
    guest_trial_interaction_limit: int = 20
    guest_trial_start_limit: int = 5
    guest_trial_start_window_seconds: int = 3600
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = ""
    smtp_use_ssl: bool = False
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")
    @property
    def allowed_origins(self) -> list[str]:
        return [v.strip() for v in self.cors_origins.split(",") if v.strip()]
    @property
    def allowed_hosts(self) -> list[str]:
        return [v.strip() for v in self.trusted_hosts.split(",") if v.strip()]

settings = Settings()

# Optional provider credentials. Keep these in the environment, never in Resource payloads.
