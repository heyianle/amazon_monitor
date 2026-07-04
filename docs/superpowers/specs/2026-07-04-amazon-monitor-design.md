# Amazon 多 Agent 数据监控系统 — 设计文档

> 日期：2026-07-04
> 状态：已批准设计

---

## 1. 概述

构建一个基于 **Playwright 浏览器自动化 + 多 Agent 协作架构** 的亚马逊商品/店铺数据监控系统。用户可创建监控任务（指定店铺链接或商品链接），系统按自定义时间间隔自动采集全维度数据，检测变化后通过本地日志和远程推送通知用户。

## 2. 系统架构

```
┌─────────────────────────────────────────────────────────────────────┐
│                        Amazon Monitor System                         │
│                                                                      │
│  ┌────────────┐    ┌──────────────┐    ┌──────────────────────────┐ │
│  │ Scheduler  │───►│ Orchestrator │───►│   Agent Pipeline         │ │
│  │ Agent      │    │ Agent        │    │                          │ │
│  │ (定时任务)   │    │ (同步编排)     │    │  ┌────────┐ ┌────────┐  │ │
│  └────────────┘    └──────────────┘    │  │Scraper │►│ Parser │  │ │
│                                          │  │ Agent  │ │ Agent  │  │ │
│                                          │  └───┬────┘ └───┬────┘  │ │
│                                          │      │          │       │ │
│                                          │      ▼          ▼       │ │
│                                          │  ┌────────┐ ┌────────┐  │ │
│                                          │  │Proxy   │ │AI      │  │ │
│                                          │  │Manager │ │Extract │  │ │
│                                          │  └────────┘ └────────┘  │ │
│                                          └──────────────────────────┘ │
│                                                      │                │
│                                         ┌────────────▼───────────┐   │
│                                         │    Analyzer Agent       │   │
│                                         │  (变化检测 & Diff)      │   │
│                                         └────────────┬───────────┘   │
│                                                      │                │
│                                         ┌────────────▼───────────┐   │
│                                         │    Notifier Agent       │   │
│                                         │  (日志 + 远程推送)      │   │
│                                         └────────────┬───────────┘   │
│                                                      │                │
│  ┌────────────────────────────────────────────────────▼───────────┐  │
│  │                       Store (SQLAlchemy + SQLite)              │  │
│  └────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
```

### 核心 Agent 一览

| Agent | 职责 | 输入 | 输出 |
|-------|------|------|------|
| **Scheduler** | 基于 APScheduler 管理定时任务，到期直接调 Orchestrator | 用户配置（MonitorRule） | 采集指令 |
| **Orchestrator** | 同步编排采集流程：Scraper → Parser → Analyzer → Notifier | 采集指令（product_id, url） | 最终执行完成状态 |
| **Scraper** | 使用 Playwright 获取原始页面 HTML | URL + 浏览器上下文 | 原始 HTML / Captcha 检测结果 |
| **Parser** | 从 HTML 中结构化提取商品数据 | 原始 HTML | 结构化 dict |
| **Analyzer** | 对比新数据与最近历史快照，生成变化事件 | 新数据 + 历史快照 | ChangeEvent[] |
| **Notifier** | 将变化事件写入日志并通过 Webhook/邮件推送 | ChangeEvent[] | 日志记录 + 推送结果 |
| **Proxy Manager** | 代理 IP 池管理与轮换 | 代理获取请求 | 可用代理 IP |

### 数据流

```
用户创建监控任务（写入 MonitorRule）
  → Scheduler 加载规则，按用户设定的间隔触发
  → 调用 Orchestrator.run(product_id, url)
      ├─ await Scraper.run(url)        → HTML
      ├─ await Parser.run(html)        → 结构化 dict
      ├─ await Analyzer.run(product_id, new_data) → ChangeEvent[]
      ├─ 新快照写入 ProductSnapshot
      └─ 如有变化 → await Notifier.run(ChangeEvent[])
```

### 两种任务类型

1. **店铺监控**：用户提供 Amazon 店铺链接 → 系统自动解析店铺下所有 ASIN → 每个商品创建独立监控规则
2. **单品监控**：用户提供商品链接或 ASIN → 直接创建该商品的监控规则

## 3. 数据模型

### 核心表

**Store**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PK | 自增主键 |
| store_url | TEXT UK | 店铺链接 |
| store_name | TEXT | 店铺名称 |
| seller_id | TEXT | 卖家 ID |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |

**Product**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PK | 自增主键 |
| asin | TEXT UK | Amazon ASIN |
| store_id | INTEGER FK | 所属店铺 |
| title | TEXT | 商品标题 |
| brand | TEXT | 品牌 |
| category | TEXT | 分类 |
| image_url | TEXT | 主图 URL |
| url | TEXT | 商品链接 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |

**ProductSnapshot**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PK | 自增主键 |
| product_id | INTEGER FK | 商品 ID |
| price | DECIMAL(10,2) | 当前价格 |
| currency | TEXT(3) | 货币代码 |
| stock_status | TEXT | in_stock / out_of_stock |
| bsr | INTEGER | Best Seller Rank |
| bsr_category | TEXT | BSR 所属分类 |
| rating | DECIMAL(3,2) | 评分 |
| review_count | INTEGER | 评论数量 |
| title | TEXT | 采集时的标题快照 |
| raw_data | JSON | 完整原始数据 JSON |
| snapshot_time | DATETIME | 采集时间戳 |

**ChangeEvent**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PK | 自增主键 |
| product_id | INTEGER FK | 商品 ID |
| event_type | TEXT | price_change / stock_change / bsr_change / rating_change / review_change / listing_change |
| field_name | TEXT | 变化的字段名 |
| old_value | TEXT | 旧值 |
| new_value | TEXT | 新值 |
| diff | JSON | 详细变化内容 |
| notified | BOOLEAN | 是否已通知 |
| created_at | DATETIME | 事件时间 |

**MonitorRule**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PK | 自增主键 |
| product_id | INTEGER FK | 商品 ID（必填，单品监控） |
| store_id | INTEGER FK | 店铺 ID（可选，店铺监控） |
| interval_minutes | INTEGER | 采集间隔（分钟） |
| enabled | BOOLEAN | 是否启用 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |

> 注意：店铺监控本质上是为店铺下每个商品创建一条 MonitorRule，便于统一调度。

### 存储策略

- **ORM**：SQLAlchemy 2.0（声明式映射）
- **数据库**：SQLite（默认）→ 预留 Alembic 迁移支持 PostgreSQL/MySQL
- **快照保留**：默认保留最近 30 天 ProductSnapshot，ChangeEvent 永久保留
- **迁移管理**：Alembic 管理数据库版本迁移

## 4. 采集与反封锁策略

### 采集架构

```
Scraper Agent
  ├─ 策略层：代理轮换、UA 轮换、请求间隔
  ├─ 执行层：Playwright + playwright-stealth
  └─ 后处理层：页面验证、Captcha 检测、重试决策
```

### 反封锁措施（分层）

| 层级 | 措施 | 说明 |
|------|------|------|
| L0 - 基础伪装 | 随机 User-Agent、合理 Headers | 最基本请求伪装 |
| L1 - 浏览器自动化 | Playwright + stealth 插件 | 绕过简单浏览器检测 |
| L2 - 行为模拟 | 随机鼠标移动、随机等待(3-8s)、滚动 | 模拟人类行为 |
| L3 - IP 代理池 | 住宅代理池，轮流切换 | 突破 IP 频率限制 |
| L4 - Cookie 预热 | 定期访问亚马逊热门页面 | 减少 Captcha 触发 |
| L5 - Captcha 处理 | 检测 → 换 IP/Cookie 重试(最多3次) | 最终防线 |

### 降级策略

```
采集失败 → Captcha 检测？
  ├─ 是 → 标记代理不可用 → 换 IP 重试（最多 3 次）
  └─ 否 → 重试 2 次 → 仍失败 → 记录失败日志 → 告警
```

### 请求限速

- 同一代理 IP 两次请求间隔 ≥ 10 秒
- 使用 asyncio 并发控制多商品采集，但控制并发数 ≤ 3

## 5. Agent 协作机制

Agent 之间通过 **同步函数调用** 通信，由 Orchestrator 统一编排：

```python
# Orchestrator 示例流程
class OrchestratorAgent(BaseAgent):
    async def run(self, product_id: int, url: str):
        try:
            # 1. 采集
            html = await self.scraper.run(url)
            if not html:
                return AgentResult(success=False, error="scrape failed")

            # 2. 解析
            data = await self.parser.run(html)

            # 3. 分析变化
            events = await self.analyzer.run(product_id, data)

            # 4. 保存快照
            await self.store.save_snapshot(product_id, data)

            # 5. 通知
            if events:
                await self.notifier.run(events)

            return AgentResult(success=True, data={"events": events})
        except Exception as e:
            return AgentResult(success=False, error=str(e))
```

每个 Agent 继承统一基类：

```python
class BaseAgent:
    async def run(self, context: AgentContext) -> AgentResult:
        raise NotImplementedError
```

## 6. 项目结构

```
amazon_monitor/
├── main.py                    # 入口：启动 Scheduler
├── config.py                  # 全局配置
├── requirements.txt
│
├── agents/
│   ├── __init__.py
│   ├── base.py                # BaseAgent 抽象基类
│   ├── scheduler.py           # Scheduler Agent
│   ├── orchestrator.py        # Orchestrator Agent
│   ├── scraper.py             # Scraper Agent
│   ├── parser.py              # Parser Agent
│   ├── analyzer.py            # Analyzer Agent
│   └── notifier.py            # Notifier Agent
│
├── core/
│   ├── proxy_manager.py       # 代理池管理
│   ├── browser_pool.py        # Playwright 浏览器实例管理
│   └── captcha_handler.py     # Captcha 检测
│
├── models/
│   ├── __init__.py
│   ├── database.py            # SQLAlchemy 引擎 + Session
│   └── tables.py              # ORM 模型
│
├── services/
│   ├── store_service.py       # 数据库读写操作
│   └── url_parser.py          # 亚马逊链接解析
│
├── notifiers/
│   ├── logger.py              # 本地日志通知
│   ├── mail.py                # 邮件通知
│   └── webhook.py             # Webhook 推送
│
├── migrations/                # Alembic 迁移
│
├── cli.py                     # 命令行管理工具
└── web/                       # 可选：Web 管理界面
    ├── app.py
    └── templates/
```

## 7. 技术栈

| 组件 | 选型 | 理由 |
|------|------|------|
| 语言 | Python 3.12+ | 最新稳定版 |
| 浏览器自动化 | Playwright | 快速、现代、内置 stealth 支持 |
| 数据存储 | SQLAlchemy 2.0 + SQLite → PostgreSQL/MySQL | ORM 统一接口，Alembic 迁移 |
| 定时调度 | APScheduler | 轻量级，支持 cron 和间隔调度 |
| 通知推送 | smtplib + requests | 零额外依赖，支持邮件和 Webhook |
| CLI | click | 易用的命令行接口 |

## 8. 边界与限制

1. **亚马逊反爬是持续对抗** — Captcha 和 IP 封锁无法完全避免，系统设计为最多重试 3 次，失败后记录并告警
2. **不提供批量采集** — 本系统设计用于有限的关注商品列表（建议 ≤ 100 个商品），非大规模数据采集
3. **仅限公开数据** — 不爬取需要登录的页面（如卖家后台）
4. **评论全文不存储** — 仅存储评论数量和评分，不存储评论内容
5. **店铺链接解析** — 首次创建店铺监控时，需要全量扫描店铺商品列表获取 ASIN，后续只监控已发现的 ASIN

## 9. 后续可扩展方向

- Parser Agent 引入 LLM 兜底解析（应对亚马逊页面结构变化）
- Web 管理界面（Flask/FastAPI + 简单前端）
- 数据导出（CSV/Excel）
- 多用户支持
- 部署为 Docker 容器
