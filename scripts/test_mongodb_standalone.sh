#!/bin/bash

# MongoDB 单独测试脚本
# 用于排查 MongoDB 初始化问题

set -e

echo "================================================================================"
echo "🧪 MongoDB 单独测试"
echo "================================================================================"
echo ""

# 测试 Python 连接
echo "📋 步骤 1: 测试 Python 连接"
echo "--------------------------------------------------------------------------------"
python3 -c "
from pymongo import MongoClient
import sys

try:
    # 测试连接
    uri = 'mongodb://admin:tradingagents123@localhost:27017/tradingagents?authSource=admin'
    client = MongoClient(uri, serverSelectionTimeoutMS=5000)

    # 测试 ping
    client.admin.command('ping')
    print('✅ Python 连接成功')

    # 获取服务器信息
    info = client.server_info()
    print(f'   MongoDB 版本: {info[\"version\"]}')

    # 列出数据库
    dbs = client.list_database_names()
    print(f'   数据库数量: {len(dbs)}')

    # 列出集合
    db = client['tradingagents']
    collections = db.list_collection_names()
    print(f'   集合数量: {len(collections)}')

    client.close()
    sys.exit(0)
except Exception as e:
    print(f'❌ Python 连接失败: {e}')
    sys.exit(1)
"
echo ""

echo "================================================================================"
echo "📝 测试完成"
echo "================================================================================"
echo ""
echo "💡 下一步："
echo "   1. 如果测试成功，说明 MongoDB 配置正确"
echo "   2. 如果测试失败，请检查 MongoDB 服务是否运行及认证配置"
echo ""
