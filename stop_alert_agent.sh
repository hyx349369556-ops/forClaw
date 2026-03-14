#!/bin/bash

# 告警推送Agent停止脚本

PID=$(pgrep -f "alert_agent.py")

if [ -z "$PID" ]; then
    echo "告警推送Agent未运行"
    exit 1
fi

echo "正在停止告警推送Agent，PID: $PID"
kill $PID

# 等待进程停止
sleep 2

if pgrep -f "alert_agent.py" > /dev/null; then
    echo "进程未响应，强制停止"
    kill -9 $PID
fi

echo "告警推送Agent已停止"
