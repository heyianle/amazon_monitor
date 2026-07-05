# Amazon Monitor — 快速入门指南

## 系统概述

Amazon Monitor 是一个基于多 Agent 协作架构的亚马逊商品/店铺数据监控系统。它通过 Playwright 浏览器自动化采集商品数据，检测价格、库存、评分等变化，并支持多渠道通知。

## 核心特性

- **商品监控**：按 ASIN 或 URL 监控单个商品
- **店铺监控**：监控整个店铺下的所有商品
- **全维度数据**：价格、库存、BSR、评分、评论数
- **变化检测**：自动对比历史快照，生成变化事件
- **多渠道通知**：本地日志、邮件、Webhook（微信企业号、Slack 等）
- **灵活调度**：每条规则可自定义采集间隔

## 快速开始（5分钟）

### 1. 安装依赖

```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. 添加监控任务

```bash
# 监控单个商品（输入 ASIN 或完整商品链接）
python cli.py add --url "https://www.amazon.com/dp/B0EXAMPLEASIN" --interval 360

# 监控整个店铺（输入店铺链接）
python cli.py add --url "https://www.amazon.com/stores/page/STOREID" --interval 1440
```

### 3. 查看监控状态

```bash
python cli.py status
```

输出示例：
```
当前活跃监控规则: 3 条

  [1] 商品: B0EXAMPLEASIN (Example Product Title)
        间隔: 360 分钟
        状态: 启用

  [2] 商品: B0TESTASIN01 (Test Product)
        间隔: 60 分钟
        状态: 启用

  [3] 店铺: https://www.amazon.com/stores/page/B0STOREID
        间隔: 1440 分钟
        状态: 启用
```

### 4. 启动监控守护进程

```bash
python cli.py daemon
```

守护进程将在后台按设定的间隔自动采集数据、检测变化、发送通知。

### 5. 删除监控规则

```bash
# 禁用规则 1
python cli.py remove --rule-id 1
```

## 配置

通过环境变量或 `.env` 文件配置系统（前缀 `AMZ_`）：

```bash
# 数据库
export AMZ_DATABASE_URL="sqlite:///./amazon_monitor.db"

# 日志级别
export AMZ_LOG_LEVEL="INFO"

# 代理（可选，用于反爬虫）
export AMZ_PROXY_ENABLED="true"
export AMZ_PROXY_LIST="http://proxy1:8080,http://proxy2:8080"

# 邮件通知
export AMZ_SMTP_HOST="smtp.example.com"
export AMZ_SMTP_PORT="587"
export AMZ_NOTIFICATION_EMAIL_FROM="sender@example.com"
export AMZ_NOTIFICATION_EMAIL_TO="recipient@example.com"

# Webhook 通知
export AMZ_WEBHOOK_URL="https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxx"
```

完整配置参考：见 [README.md](README.md) 的配置表格

## 项目架构

### Agent 协作流程

```
SchedulerAgent（定时触发）
  ↓
OrchestratorAgent（协调编排）
  ├→ ScraperAgent（采集 HTML）
  ├→ ParserAgent（提取数据）
  ├→ AnalyzerAgent（变化检测）
  └→ NotifierAgent（发送通知）
  ↓
数据库存储
```

### 核心模块

| 模块 | 说明 |
|------|------|
| `agents/` | Agent 实现（调度、编排、采集、解析、分析、通知） |
| `core/` | 核心组件（代理管理、浏览器池、验证码检测） |
| `models/` | 数据模型（SQLAlchemy ORM） |
| `services/` | 业务逻辑（数据操作、URL 解析） |
| `notifiers/` | 通知渠道（日志、邮件、Webhook） |
| `cli.py` | 命令行工具 |
| `config.py` | 全局配置 |
| `main.py` | 系统入口 |

## 数据模型

### 核心表

**Store** — 店铺信息
```
id, store_url (唯一), store_name, seller_id, created_at, updated_at
```

**Product** — 商品信息
```
id, asin (唯一), store_id, title, brand, category, image_url, url, created_at, updated_at
```

**ProductSnapshot** — 商品快照（历史数据）
```
id, product_id, price, currency, stock_status, bsr, bsr_category, rating, review_count, 
title, raw_data (JSON), snapshot_time
```

**MonitorRule** — 监控规则
```
id, product_id, store_id, interval_minutes, enabled, created_at, updated_at
```

**ChangeEvent** — 变化事件
```
id, product_id, event_type, field_name, old_value, new_value, diff (JSON), notified, created_at
```

## 常见操作

### 查看监控日志

```bash
# 实时查看日志输出
tail -f amazon_monitor.log

# 查看最近的 50 条日志
tail -50 amazon_monitor.log
```

### 查看数据库内容

```bash
sqlite3 amazon_monitor.db

# 查看所有店铺
sqlite> SELECT id, store_url, store_name FROM stores;

# 查看所有商品
sqlite> SELECT id, asin, title FROM products;

# 查看监控规则
sqlite> SELECT id, product_id, interval_minutes, enabled FROM monitor_rules;

# 查看最新的变化事件
sqlite> SELECT id, product_id, event_type, old_value, new_value FROM change_events ORDER BY created_at DESC LIMIT 10;
```

### 重置数据库

```bash
# 删除现有数据库（谨慎操作！）
rm amazon_monitor.db

# 重新初始化
python -c "from models.database import init_db; init_db()"
```

## 反爬虫策略

系统采用分层反爬虫措施：

1. **基础伪装** — 随机 User-Agent、合理请求头
2. **浏览器自动化** — Playwright + stealth 插件
3. **行为模拟** — 随机鼠标移动、随机等待、滚动
4. **IP 代理池** — 支持住宅代理轮流切换
5. **Cookie 预热** — 定期访问亚马逊热门页面
6. **验证码处理** — 检测 → 换 IP 重试（最多 3 次）

## 运行测试

```bash
# 运行所有测试
pytest

# 运行特定模块的测试
pytest tests/agents/

# 生成覆盖率报告
pytest --cov=amazon_monitor tests/
```

## 故障排查

### 问题 1：验证码频繁出现

**原因**：请求过于频繁或 IP 被识别

**解决**：
- 增加请求间隔：`export AMZ_REQUEST_DELAY_MIN="5.0"` 和 `AMZ_REQUEST_DELAY_MAX="15.0"`
- 启用代理池：`export AMZ_PROXY_ENABLED="true"` 和 `AMZ_PROXY_LIST="..."`
- 减少并发数：`export AMZ_MAX_CONCURRENT_SCRAPES="1"`

### 问题 2：采集失败，无法获取数据

**原因**：网络不稳定、页面结构变化、IP 被临时封锁

**解决**：
- 检查网络连接
- 查看日志输出确认错误类型
- 等待 IP 解封（通常 1-24 小时）
- 尝试换代理 IP

### 问题 3：通知未发送

**原因**：未配置通知渠道或配置错误

**解决**：
- 检查 `.env` 文件中的 `AMZ_WEBHOOK_URL` 或邮件配置
- 确认 Webhook URL 有效且可访问
- 查看日志确认通知处理过程

## 项目状态

- ✅ 核心 Agent 系统：完整实现
- ✅ 数据模型与 ORM：完整实现
- ✅ CLI 工具：完整实现
- ✅ 单元测试：66 个测试全部通过
- ✅ 反爬虫策略：5 层防护完整实现
- ✅ 多渠道通知：日志、邮件、Webhook 支持

## 后续扩展方向

- Web 管理界面（Flask/FastAPI + 前端）
- LLM 增强的 HTML 解析（应对页面结构变化）
- 多用户支持与权限管理
- Docker 容器化部署
- 数据导出（CSV/Excel）
- 统计分析与趋势预测

## 获取帮助

- 查看完整文档：[README.md](README.md)
- 查看设计文档：[docs/superpowers/specs/2026-07-04-amazon-monitor-design.md](docs/superpowers/specs/2026-07-04-amazon-monitor-design.md)
- 查看项目完成报告：[PROJECT_COMPLETION_REPORT.md](PROJECT_COMPLETION_REPORT.md)
- 查看验证报告：[VERIFICATION.md](VERIFICATION.md)

---

**祝您使用愉快！** 🚀
