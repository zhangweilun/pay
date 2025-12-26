## Product Overview

基于Python开发的Solana DEX套利机器人，实时监控Raydium和Jupiter两个去中心化交易所的价格差异，自动识别套利机会并执行交易，同时提供完整的数据监控和日志记录功能。

## Core Features

- 实时价格监控：监听Raydium和Jupiter上的交易对价格
- 套利机会检测：计算两个DEX之间的价格差和利润空间
- 自动交易执行：当利润超过阈值时自动执行套利交易
- 风险控制：设置滑点保护、最小利润阈值、最大交易金额
- 数据监控：记录价格历史、交易记录、套利统计
- 日志系统：详细的操作日志和错误追踪
- 配置管理：灵活的交易参数配置

## Tech Stack

- **编程语言**: Python 3.10+
- **区块链交互**: solana-py, solders
- **DEX集成**: Jupiter API, Raydium SDK
- **数据存储**: SQLite (交易记录), Redis (缓存)
- **异步处理**: asyncio, aiohttp
- **日志系统**: Python logging + loguru
- **配置管理**: pydantic + YAML
- **监控面板**: Streamlit (可选)
- **测试框架**: pytest, pytest-asyncio

## System Architecture

```mermaid
graph TD
    A[价格监控模块] --> B[套利分析引擎]
    C[Raydium API] --> A
    D[Jupiter API] --> A
    B --> E{利润判断}
    E -->|大于阈值| F[交易执行模块]
    E -->|小于阈值| A
    F --> G[Solana区块链]
    A --> H[数据存储模块]
    B --> H
    F --> H
    I[日志系统] --> B
    I --> F
```

## Module Division

- **monitor**: 价格监控模块，负责从DEX获取实时价格
- **analyzer**: 套利分析引擎，计算价差和利润
- **executor**: 交易执行模块，负责链上交易
- **storage**: 数据存储模块，管理历史数据
- **logger**: 日志系统，记录所有操作
- **config**: 配置管理

## Data Flow

```mermaid
flowchart LR
    Start[程序启动] --> Init[加载配置]
    Init --> Monitor{价格监控}
    Monitor --> GetPrices[获取Raydium/Jupiter价格]
    GetPrices --> Analyze[计算价差]
    Analyze --> CheckProfit{利润检查}
    CheckProfit -->|是| Execute[执行交易]
    CheckProfit -->|否| Monitor
    Execute --> Log[记录日志]
    Log --> Store[存储数据]
    Store --> Monitor
```

## Implementation Details

### Core Directory Structure

```
solana-dex-arbitrage-bot/
├── src/
│   ├── config/           # 配置文件
│   │   ├── settings.py
│   │   └── config.yaml
│   ├── monitor/          # 价格监控
│   │   ├── raydium.py
│   │   ├── jupiter.py
│   │   └── price_monitor.py
│   ├── analyzer/         # 套利分析
│   │   ├── arbitrage.py
│   │   └── profit_calc.py
│   ├── executor/         # 交易执行
│   │   ├── swap.py
│   │   └── transaction.py
│   ├── storage/          # 数据存储
│   │   ├── database.py
│   │   └── models.py
│   ├── utils/            # 工具函数
│   │   ├── logger.py
│   │   └── helpers.py
│   └── main.py           # 主程序入口
├── tests/                # 测试文件
├── logs/                 # 日志目录
├── data/                 # 数据目录
├── requirements.txt
└── README.md
```

### Key Code Structures

```python
# 配置模型
from pydantic import BaseModel
from typing import List

class TradingPair(BaseModel):
    base_token: str
    quote_token: str

class ArbitrageConfig(BaseModel):
    wallet_private_key: str
    trading_pairs: List[TradingPair]
    min_profit_threshold: float  # 最小利润阈值(%)
    max_slippage: float          # 最大滑点(%)
    max_trade_amount: float      # 最大交易金额(SOL)
    rpc_endpoint: str

# 价格监控器
class PriceMonitor:
    async def fetch_raydium_price(self, pair: TradingPair) -> float:
        """获取Raydium价格"""
        pass
    
    async def fetch_jupiter_price(self, pair: TradingPair) -> float:
        """获取Jupiter价格"""
        pass

# 套利分析器
class ArbitrageAnalyzer:
    def calculate_profit(self, price1: float, price2: float) -> float:
        """计算套利利润"""
        pass
    
    def should_execute(self, profit: float) -> bool:
        """判断是否执行交易"""
        pass

# 交易执行器
class TransactionExecutor:
    async def execute_swap(self, dex: str, input_token: str, 
                          output_token: str, amount: float) -> str:
        """执行交换交易"""
        pass
```

### Technical Implementation Plan

1. **Solana连接和钱包管理**

- 问题：需要安全地连接Solana网络并管理钱包私钥
- 解决方案：使用solana-py库，配置环境变量存储私钥
- 实现步骤：安装依赖、创建配置类、实现钱包初始化

2. **实时价格获取**

- 问题：从Raydium和Jupiter获取准确的实时价格
- 解决方案：使用DEX的公开API和WebSocket连接
- 实现步骤：研究DEX API文档、实现价格获取函数、添加重试机制

3. **套利机会检测**

- 问题：准确计算价差并考虑gas费用
- 解决方案：实现利润计算公式，包含交易手续费和gas费
- 实现步骤：定义计算逻辑、添加利润阈值判断、实现轮询机制

4. **交易执行优化**

- 问题：确保交易及时执行并处理失败情况
- 解决方案：使用异步处理，添加超时和重试机制
- 实现步骤：实现交易构建、签名和广播、添加交易状态跟踪

### Integration Points

- **Solana RPC**: 主网或开发网RPC节点
- **Jupiter API**: 用于最优路径查找和报价
- **Raydium API**: 用于获取流动性和价格信息
- **数据库**: SQLite存储交易历史
- **日志文件**: 按日期分割的日志文件

## Technical Considerations

### Performance Optimization

- 使用异步IO提高并发性能
- 实现价格缓存减少API调用
- 使用连接池管理HTTP请求
- 优化数据库查询索引

### Security Measures

- 私钥加密存储
- 环境变量管理敏感信息
- 交易金额限制
- 滑点保护机制
- 异常交易监控

### Scalability

- 模块化设计便于添加新DEX
- 配置化交易对管理
- 支持多线程/多进程
- 数据库支持迁移到PostgreSQL

### Development Workflow

- 使用虚拟环境管理依赖
- Git版本控制
- 单元测试覆盖核心逻辑
- 日志级别可配置
- 支持模拟交易模式