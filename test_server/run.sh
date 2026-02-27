#!/bin/bash
# 启动测试服务器，端口 5088（避免与生产 5087 冲突）
cd "$(dirname "$0")"
echo "测试服务器启动: http://0.0.0.0:5088"
echo "API 文档: http://0.0.0.0:5088/docs"
echo "查看新闻: http://0.0.0.0:5088/news/list"
echo "统计信息: http://0.0.0.0:5088/news/stats"
python3 -m uvicorn app:app --host 0.0.0.0 --port 5088
