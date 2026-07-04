# Amazon Monitor — Multi-Agent Data Monitoring System

基于 Playwright 浏览器自动化 + 多 Agent 协作架构的亚马逊商品/店铺数据监控系统。

## Features / 功能

- **Product Monitoring** — Monitor individual products by ASIN or URL
- **Store Monitoring** — Monitor all products under a store via store URL
- **Full-Dimension Data** — Price, stock, BSR, rating, review count, listing details
- **Change Detection** — Auto-compare against historical snapshots, generate change events
- **Multi-Channel Notification** — Local log + Email + Webhook (WeChat Work, Slack, etc.)
- **Flexible Scheduling** — Each monitoring rule has its own custom collection interval

## Quick Start / 快速开始

```bash
# Install dependencies
pip install -r requirements.txt
playwright install chromium

# Configuration (optional: set env vars or create .env file)
$env:AMZ_LOG_LEVEL="INFO"
$env:AMZ_SMTP_HOST="smtp.example.com"

# Add monitoring
python cli.py add --url "https://www.amazon.com/dp/B0EXAMPLEASIN" --interval 360

# Start daemon
python cli.py daemon

# Check status
python cli.py status
```

## Project Structure / 项目结构

```
amazon_monitor/
├── agents/          # Agent implementations (Base, Scheduler, Orchestrator, Scraper, Parser, Analyzer, Notifier)
├── core/            # Core components (ProxyManager, BrowserPool, CaptchaHandler)
├── models/          # Data models (SQLAlchemy ORM)
├── services/        # Service layer (StoreService, URLParser)
├── notifiers/       # Notification channels (Log, Mail, Webhook)
├── cli.py           # Command-line interface
├── config.py        # Global configuration (Pydantic Settings)
├── main.py          # System entry point
└── requirements.txt # Python dependencies
```

## Configuration / 配置

Configure via environment variables or `.env` file (prefix `AMZ_`):

| Variable | Default | Description |
|----------|---------|-------------|
| `AMZ_DATABASE_URL` | `sqlite:///./amazon_monitor.db` | Database connection string |
| `AMZ_PROXY_ENABLED` | `false` | Enable proxy support |
| `AMZ_PROXY_LIST` | `""` | Comma-separated proxy URLs (`http://user:pass@host:port`) |
| `AMZ_REQUEST_DELAY_MIN` | `3.0` | Minimum request delay (seconds) |
| `AMZ_REQUEST_DELAY_MAX` | `8.0` | Maximum request delay (seconds) |
| `AMZ_MAX_RETRIES` | `3` | Maximum scrape retries |
| `AMZ_BROWSER_HEADLESS` | `true` | Run browser in headless mode |
| `AMZ_SMTP_HOST` | `""` | SMTP server for email notifications |
| `AMZ_SMTP_PORT` | `587` | SMTP port |
| `AMZ_NOTIFICATION_EMAIL_FROM` | `""` | Sender email address |
| `AMZ_NOTIFICATION_EMAIL_TO` | `""` | Recipient email address |
| `AMZ_WEBHOOK_URL` | `""` | Webhook URL (WeChat Work / Slack) |
| `AMZ_LOG_LEVEL` | `INFO` | Logging level |
| `AMZ_SNAPSHOT_RETENTION_DAYS` | `30` | Days to keep historical snapshots |
| `AMZ_MAX_CONCURRENT_SCRAPES` | `3` | Max concurrent scrape tasks |

## CLI Usage / 命令行使用

```bash
# Add a product monitoring rule
python cli.py add --url "https://www.amazon.com/dp/ASINCODE" --interval 360

# Add a store monitoring rule
python cli.py add --url "https://www.amazon.com/stores/page/STOREID" --interval 1440

# List all active monitoring rules
python cli.py status

# Remove a monitoring rule
python cli.py remove --rule-id 1

# Start the monitoring daemon
python cli.py daemon
```

## Architecture / 架构

The system uses a multi-agent pipeline:

1. **SchedulerAgent** — Triggers monitoring tasks on schedule (APScheduler)
2. **OrchestratorAgent** — Manages workflow with retry and error handling
3. **ScraperAgent** — Controls Playwright browser to scrape Amazon pages
4. **ParserAgent** — Extracts structured data from raw HTML
5. **AnalyzerAgent** — Compares with historical snapshots, detects changes
6. **NotifierAgent** — Sends alerts through configured channels

## License

MIT
