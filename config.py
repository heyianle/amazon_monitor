from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    database_url: str = "sqlite:///./amazon_monitor.db"

    # Scraper
    proxy_enabled: bool = False
    proxy_list: str = ""  # comma-separated: http://user:pass@host:port
    request_delay_min: float = 3.0
    request_delay_max: float = 8.0
    max_retries: int = 3
    browser_headless: bool = True

    # Notification
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    notification_email_from: str = ""
    notification_email_to: str = ""
    webhook_url: str = ""

    # System
    log_level: str = "INFO"
    snapshot_retention_days: int = 30
    max_concurrent_scrapes: int = 3

    model_config = {"env_prefix": "AMZ_", "env_file": ".env"}


settings = Settings()
