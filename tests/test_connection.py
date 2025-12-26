#!/usr/bin/env python3
"""
环境连接测试
功能:
1. 连接到 Solana RPC 节点
2. 从 .env 加载钱包私钥
3. 查询钱包余额
4. 验证网络类型（测试网/主网）
"""

import os
import asyncio
from dotenv import load_dotenv
from solana.rpc.async_api import AsyncClient
from solders.keypair import Keypair
from solders.pubkey import Pubkey
from base58 import b58decode

# 加载环境变量
load_dotenv()


async def test_connection():
    print("=== Solana 连接测试 ===\n")

    # 1. 加载配置
    rpc_url = os.getenv("DEFAULT_RPC", "https://api.devnet.solana.com")
    print(f"📡 连接到 RPC: {rpc_url}")

    # 2. 创建连接
    client = AsyncClient(rpc_url)

    try:
        # 3. 加载钱包
        private_key = os.getenv("WALLET_PRIVATE_KEY")
        if not private_key:
            print("❌ 错误: 未找到 WALLET_PRIVATE_KEY 环境变量")
            print("💡 请在 .env 文件中设置 WALLET_PRIVATE_KEY")
            return

        # 4. 解码私钥
        try:
            keypair_bytes = b58decode(private_key)
            if len(keypair_bytes) == 64:
                # 64 字节：完整密钥对（私钥+公钥）
                keypair = Keypair.from_bytes(keypair_bytes)
            elif len(keypair_bytes) == 32:
                # 32 字节：仅私钥，从种子创建
                keypair = Keypair.from_seed(keypair_bytes)
            else:
                raise ValueError(f"无效的私钥长度: {len(keypair_bytes)}，期望 32 或 64 字节")
            print("🔑 钱包加载成功")
            print(f"📮 地址: {keypair.pubkey()}")
        except Exception as e:
            print(f"❌ 错误: 私钥格式无效")
            print(f"错误详情: {e}")
            return

        # 5. 查询余额
        try:
            balance_response = await client.get_balance(keypair.pubkey())
            balance_lamports = balance_response.value
            balance_sol = balance_lamports / 1e9  # 1 SOL = 1,000,000,000 lamports
            print(f"💰 余额: {balance_sol:.6f} SOL")
            print(f"   (Lamports): {balance_lamports}")
        except Exception as e:
            print(f"❌ 查询余额失败: {e}")

        # 6. 检查网络类型
        try:
            version = await client.get_version()
            print(f"🌐 Solana 版本: {version}")
        except Exception as e:
            print(f"❌ 获取版本信息失败: {e}")

        if "devnet" in rpc_url:
            print("🧪 网络: Devnet (测试网)")
        elif "testnet" in rpc_url:
            print("🧪 网络: Testnet (测试网)")
        else:
            print("🚀 网络: Mainnet-beta (主网)")

        # 7. 测试获取最新区块
        try:
            slot = await client.get_slot()
            print(f"📦 当前区块高度: {slot}")
        except Exception as e:
            print(f"❌ 获取区块高度失败: {e}")

        print("\n✅ 连接测试完成!")

    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(test_connection())
