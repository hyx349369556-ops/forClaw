#!/bin/bash

# 告警推送Agent启动脚本

cd /root/.openclaw/workspace

# 检查是否已经在运行
if pgrep -f "alert_agent.py" > /dev/null; then
    echo "告警推送Agent已经在运行中"
    exit 1
fi

# 启动Agent，后台运行，输出日志到文件
nohup python3 alert_agent.py >> alert_agent.out 2>&1 &

echo "告警推送Agent已启动，PID: $!"
echo "日志文件: /root/.openclaw/workspace/alert_agent.log"
echo "标准输出: /root/.openclaw/workspace/alert_agent.out"
