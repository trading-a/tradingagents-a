# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 语言规范
编程交互用中文

## Project Overview

TradingAgents-A 是基于多智能体与大模型的股票分析学习平台，源自 [TauricResearch/TradingAgents](https://github.com/TauricResearch/TradingAgents)。

**版本**: v1.0.0 | **Python**: >=3.10 | **Node**: >=18.0

### 许可证
- **Apache 2.0 开源**: `tradingagents/`, `cli/`, `config/`, `web/`, `tests/`, `utils/`, `scripts/`, `docs/` 等
- **专有（需商业授权）**: `app/` (FastAPI后端), `frontend/` (Vue前端)

## Quick Start

### Python 环境
- 开发环境在 `venv/` 目录下。
- 环境安装方式：
```bash
# 推荐使用 uv（项目已包含 uv.lock）
uv pip install -e .

# 备选方案
pip install -e .
```

### 后端 (FastAPI)
```bash
# 本地开发 (先激活venv环境)
.venv\Scripts\python -m app   （开发环境推荐此方式启动）
# 生成部署
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 前端 (Vue 3)
```bash
cd frontend
npm install      # 或 yarn
npm run dev      # 开发模式，默认 localhost:5173（Vite 将 /api 代理到 localhost:8000）
npm run build    # 生产构建（含 vue-tsc 类型检查）
npm run lint     # ESLint
npm run format   # Prettier 格式化
npm run type-check  # 仅 TypeScript 类型检查（不构建）
```

## 测试

```bash
# 运行所有单元测试（默认跳过集成测试）
cd tests && pytest

# 运行特定测试
cd tests && pytest unit/test_file.py
cd tests && pytest -k "test_name_keyword"

# 包含集成测试
cd tests && pytest -m integration

# 带详细输出
cd tests && pytest -v -s
```

测试配置: [tests/pytest.ini](tests/pytest.ini) — 默认 `testpaths = tests`，跳过 `integration` 标记的测试。

## CLI 使用

```bash
# 交互式分析流程（基于 questionary + rich）
python cli/main.py

# 检查配置状态
python cli/main.py config

# 测试配置是否正确
python cli/main.py test
```

## 数据源初始化

```bash
# CLI 方式
python cli/main.py init-data

# 或通过 Python 直接调用
python -c "from cli.akshare_init import init_all; init_all()"
```

## Architecture Overview

### 分层架构图

```
┌─────────────────────────────────────────────────────────┐
│                    Frontend (Vue 3 + Element Plus)       │
│  Dashboard | Analysis | Screening | Reports | Settings   │
└──────────────────────┬──────────────────────────────────┘
                       │ HTTP/REST + SSE + WebSocket
┌──────────────────────▼──────────────────────────────────┐
│                FastAPI Backend (app/)                    │
│  Routers → Services → Workers → MongoDB + Redis         │
│  Auth | Analysis Queue | Reports | Data Sync | Cache    │
└──────────────────────┬──────────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────────┐
│        Core Multi-Agent Framework (tradingagents/)       │
│                                                          │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐              │
│  │  LLM     │  │  Agents  │  │  Graph   │              │
│  │ Clients  │  │          │  │ (LangGraph)             │
│  │ (Factory)│  │ Analysts │  │ TradingGraph            │
│  │          │  │ Managers │  │ Propagation             │
│  │ OpenAI   │  │ Researcher│ │ Signal Processing       │
│  │ Google   │  │ Debators │  │ Conditional Logic       │
│  │ DeepSeek │  │ Trader   │  │ Reflection             │
│  │ Anthropic│  └────┬─────┘  └──────────┘              │
│  │ DashScope│       │                                     │
│  └──────────┘       │                                     │
│                     ▼                                     │
│  ┌──────────────────────────────────────────────────┐    │
│  │            Dataflows / Data Sources               │    │
│  │  A股: Tushare | AKShare | BaoStock               │    │
│  │  港股: AKShare HK | Finnhub                      │    │
│  │  美股: yfinance | Finnhub | Alpha Vantage        │    │
│  │  新闻: Google News | Reddit | Chinese Finance    │    │
│  └──────────────────────────────────────────────────┘    │
└──────────────────────────────────────────────────────────┘
```

### 核心多智能体分析流程 (LangGraph State Machine)

单次股票分析通过 LangGraph 状态图驱动，关键阶段如下：

1. **Research & Analysis** — 分析师团队并行运行：
   - Market Analyst（技术分析）、Fundamentals Analyst（基本面）、News Analyst（新闻舆情）、Social Media Analyst（社交媒体情绪）
   - 中国市场额外启用 China Market Analyst（A股特性分析）
2. **Debate** — 多空研究员（Bull/Bear Researcher）基于分析结果辩论，输出多空论点
3. **Risk Assessment** — 风险辩论（Aggressive/Conservative/Neutral Debator 三方视角）评估风险等级
4. **Trader Decision** — 交易员综合所有信号，输出最终决策（买入/卖出/持有 + 置信度）
5. **Reflection** — 反思机制记录历史决策，用于后续分析的记忆增强

入口类: [tradingagents/graph/trading_graph.py](tradingagents/graph/trading_graph.py) — `TradingAgentsGraph`

### 1. 核心多智能体框架 — `tradingagents/`

这是最核心的包，包含完整的 LangGraph 多智能体交易系统：

- **`graph/trading_graph.py`** — 主入口 `TradingAgentsGraph` 类，定义 LangGraph 状态图
- **`graph/propagation.py`** — 前向传播流程，执行分析管线
- **`graph/conditional_logic.py`** — 条件逻辑与决策路由
- **`graph/signal_processing.py`** — 信号聚合与处理
- **`graph/reflection.py`** — 反思与记忆机制
- **`graph/setup.py`** — 图构建初始化

**Agent 体系** (`agents/`):
- **Analysts（分析师）**: `market_analyst.py`（市场分析）, `fundamentals_analyst.py`（基本面）, `news_analyst.py`（新闻）, `social_media_analyst.py`（社交）, `china_market_analyst.py`（A股）
- **Managers（经理）**: `research_manager.py`（研究管理）, `risk_manager.py`（风控）
- **Researchers（研究员）**: `bull_researcher.py`（看多）, `bear_researcher.py`（看空）
- **Risk Management**: `aggresive_debator.py`, `conservative_debator.py`, `neutral_debator.py`
- **Trader**: `trader.py`
- **Utils**: `agent_utils.py`, `agent_states.py`, `memory.py`, `instrument_utils.py`, `google_tool_handler.py`

**LLM 客户端** (`llm_clients/`):
- 工厂模式 (`factory.py`) + 适配器 (`llm_adapters/`)
- 支持: OpenAI, Google, Anthropic, DeepSeek, DashScope, 及兼容 OpenAI 协议的第三方
- `model_catalog.py` — 模型目录管理, `provider_keys.py` — provider key 规范化

**数据流** (`dataflows/`):
- `data_source_manager.py` — 数据源管理器（降级链、优先级）
- `providers/` — 分市场: `china/` (A股: tushare, akshare, baostock), `hk/` (港股), `us/` (美股)
- `cache/` — 多级缓存: Redis, MongoDB, 文件缓存
- `news/` — 新闻源: `chinese_finance.py`, `google_news.py`, `reddit.py`
- `stock_data_service.py` — 统一股票数据服务

### 2. FastAPI 后端 — `app/`

- **`main.py`** — 应用入口，初始化 FastAPI app、中间件、路由、APScheduler 定时任务。**注意**：文件开头有 Windows GBK 编码修复（`sys.stdout/stderr.reconfigure(encoding='utf-8')`），新增代码避免在 import 阶段输出 emoji 字符。
- **`core/`** — 核心服务: `config.py` (Pydantic Settings，环境变量通过 `.env` 注入), `database.py` (MongoDB/Motor + Redis 连接管理), `redis_client.py`, `rate_limiter.py`, `logging_config.py`, `unified_config.py`
- **`routers/`** — API 路由: auth, analysis（分析队列+SSE）, screening（筛选）, reports, stocks, favorites, config, 数据源同步, scheduler, notifications 等。还包括 billing、paper（模拟交易）等模块。
- **`models/`** — MongoDB 数据模型: user, analysis, config, stock_models 等
- **`services/`** — 业务服务: schedule, sync, quotes ingestion（实时行情入库）, analysis, screening, favorites, notifications, usage_statistics 等
- **`worker/`** — 数据同步服务: tushare, akshare, baostock
- **`middleware/`** — 中间件: error handler, operation log, rate limit, request ID

**关键架构模式**：
- **分析队列**：用户提交分析请求 → 入队（MongoDB + Redis）→ Worker 异步处理 → SSE 实时推送进度 → WebSocket 推送完成通知
- **数据库隔离**：通过 `MONGODB_DATABASE_SCOPE`（auto/instance/shared）和 `MONGODB_DATABASE_INSTANCE`（如 `dev-yourname`）实现多开发者数据库隔离，避免相互干扰。`ALLOW_SHARED_DB_IN_DEBUG=false` 时禁止在 DEBUG 模式下使用共享库。
- **缓存降级链**：`integrated` 策略 → Redis → MongoDB → 文件缓存，自动降级。配置项 `TA_CACHE_STRATEGY=integrated`。

### 3. Vue 3 前端 — `frontend/`

- Vue 3 + Vite + TypeScript + Element Plus + Pinia + Vue Router
- **路径别名**（[vite.config.ts](frontend/vite.config.ts)）：`@/` → `src/`, `@components/` → `src/components/`, `@views/` → `src/views/`, `@stores/` → `src/stores/`, `@utils/` → `src/utils/`, `@types/` → `src/types/`, `@api/` → `src/api/`
- **Vite 开发代理**：`/api` → `http://localhost:8000`（含 WebSocket 代理），前端开发时无需配置 CORS
- **自动导入**：Element Plus 组件和 Vue API（`vue`, `vue-router`, `pinia`, `@vueuse/core`）通过 `unplugin-auto-import` 自动导入
- **SCSS**：全局注入 `@/styles/variables.scss`
- Router views: Dashboard, Analysis (Single/Batch), Screening, Reports, Settings, System (DB/Logs/Scheduler/Sync), Favorites, TaskCenter, PaperTrading, Learning, Stocks Detail
- Components: `DeepModelSelector`, `SyncControl`, `DataSourceStatus`, `MarketSelector`, 全局通知/确认
- API 层: `api/` 目录按功能模块划分（auth, analysis, config, stocks 等）

### 4. CLI 界面 — `cli/`

- `main.py` — 命令行入口（基于 questionary + rich），完整的交互式分析流程
- `akshare_init.py`, `baostock_init.py`, `tushare_init.py` — 数据初始化脚本

### 5. 配置系统

配置加载优先级（从高到低）：

1. **环境变量** (`.env`) → `app/core/config.py` (Pydantic Settings) — 运行时最高优先级
2. **运行时配置** (`config/settings.json`) — LLM 提供商、模型、API key 等，由 Web 配置界面管理
3. **模型目录** (`config/models.json`, `config/pricing.json`) — 可用模型列表及定价
4. **日志配置** (`config/logging.toml`)
5. **核心配置** (`tradingagents/config/`) — Provider 配置、数据库配置

**重要环境变量**（参考 `.env` 文件）：
- `MONGODB_*`, `REDIS_*` — 数据库连接（必需）
- `JWT_SECRET`, `CSRF_SECRET` — 安全配置（必需，生产环境必须修改）
- `DEEPSEEK_API_KEY` / `DASHSCOPE_API_KEY` / `OPENAI_API_KEY` 等 — LLM API 密钥（至少配置一个）
- `DEFAULT_CHINA_DATA_SOURCE` — 默认中国股票数据源（akshare/tushare/baostock）
- `NO_PROXY` — 国内数据源域名绕行代理（Windows 不支持通配符 `*`，必须使用完整域名）
- `TA_CACHE_STRATEGY` — 缓存策略（integrated/file/adaptive）
- `QUOTES_INGEST_ENABLED` — 实时行情入库开关

### 6. 数据库与缓存

- **MongoDB** — 主数据库（股票数据、用户、分析报告、配置）。使用 Motor（async）进行异步操作。
- **Redis** — 缓存 + 任务队列 + SSE/WebSocket 消息通道
- **多级缓存**: `dataflows/cache/` 支持 Redis → MongoDB → 文件降级
- **数据库版本隔离**：通过 `MONGODB_DATABASE_SCOPE` 控制，开发时每个开发者可使用独立实例库（设置 `MONGODB_DATABASE_INSTANCE=dev-yourname`）避免相互干扰

### 7. 前端路由结构 (`frontend/src/router/index.ts`)

| 路径 | 功能 | 视图 |
|------|------|------|
| `/` | 仪表盘 | Dashboard |
| `/analysis/single` | 单股分析 | SingleAnalysis |
| `/analysis/batch` | 批量分析 | BatchAnalysis |
| `/analysis/history` | 分析历史 | AnalysisHistory |
| `/screening` | 股票筛选 | Screening |
| `/reports` | 分析报告 | Reports |
| `/reports/:id` | 报告详情 | ReportDetail |
| `/stocks/:code` | 个股详情 | Stock Detail |
| `/favorites` | 自选股 | Favorites |
| `/paper-trading` | 模拟交易 | PaperTrading |
| `/settings` | 设置 | Settings (LLM/Data sources) |
| `/system/*` | 系统管理 | DB/Logs/Scheduler/Sync/OperationLogs |
| `/learning/*` | 学习中心 | Learning Center |

## LLM Provider 添加指南

1. 在 `tradingagents/llm_clients/` 添加客户端类（继承 base）
2. 在 `factory.py` 注册
3. 在 `tradingagents/dataflows/providers_config.py` 添加 provider 配置
4. 在 `app/routers/config.py` 添加 API 端点支持
5. 在前端 `constants/analysts.ts` 添加 UI 配置

## 添加新数据源指南

1. 在 `tradingagents/dataflows/providers/<market>/` 添加 provider 实现
2. 在 `data_source_manager.py` 注册到降级链
3. 在 `app/worker/` 添加同步 worker（如需定时同步）
4. 在 `app/routers/` 添加对应的初始化路由
5. 在 `app/core/config.py` 添加相关配置项
6. 在 `.env` 中添加配置示例和说明

## 关键依赖

**后端/核心**: FastAPI, Uvicorn, Pydantic, LangChain (core/openai/anthropic/google-genai), LangGraph, OpenAI, Motor (async MongoDB), Redis, APScheduler, httpx, sse-starlette

**数据源**: akshare, tushare, baostock, yfinance, finnhub-python, eodhd, Alpha Vantage

**前端**: Vue 3, Element Plus, Pinia, Vue Router, Axios, ECharts, dayjs, marked

## 同步策略

项目采用人工选择性吸收上游 [TauricResearch/TradingAgents](https://github.com/TauricResearch/TradingAgents) 更新，详见 [docs/maintenance/upstream-sync.md](docs/maintenance/upstream-sync.md) 和 [手动吸收清单](docs/maintenance/manual-upstream-absorption-checklist.md)。
