# Solana DEX Arbitrage Bot

自动化套利程序，监控Solana上Raydium和Jupiter去中心化交易所的价格差异，执行套利交易。

## 功能特性

- 实时价格监控
- 自动套利执行
- 数据记录与分析
- 风险控制机制

## 安装

```bash
# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
.venv\Scripts\activate  # Windows

# 安装依赖
pip install -e .
```

## 配置

1. 复制 `.env.example` 到 `.env`
2. 填入你的钱包私钥和RPC端点

```bash
cp .env.example .env
```

## 运行

```bash
python src/main.py
```

## 警告

本程序仅供学习和研究使用。加密货币交易存在风险，请谨慎操作。
