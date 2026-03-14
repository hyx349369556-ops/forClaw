#!/bin/bash
# 股票异动监控启动脚本

echo "🚀 启动A股股票异动监控服务..."
echo "监控阈值:"
echo "- 成交额 > 5亿"
echo "- 涨跌幅 > 3%"
echo "- 市值 > 200亿"
echo "- 推送QQ: A542A4E92165E4B6A608072538B5CF04"
echo ""

# 启动实时监控（后台运行）
nohup python3 /root/.openclaw/workspace/stock_monitor_simple.py --mode monitor > /var/log/stock_monitor.log 2>&1 &
MONITOR_PID=$!
echo "实时监控服务已启动，PID: $MONITOR_PID"
echo "日志文件: /var/log/stock_monitor.log"
echo ""

# 添加每日盘后汇总cron任务
echo "添加每日16:30盘后汇总任务..."
(crontab -l 2>/dev/null | grep -v "stock_monitor_simple.py --mode summary"; echo "30 16 * * 1-5 python3 /root/.openclaw/workspace/stock_monitor_simple.py --mode summary") | crontab -

echo ""
echo "✅ 股票异动监控服务部署完成！"
echo "实时监控每3分钟扫描一次，异动即时推送"
echo "每个交易日16:30推送当日异动汇总"
