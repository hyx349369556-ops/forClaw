#!/bin/bash
# 股票资讯收集定时任务脚本

# A股盘前收集 (8:30 执行)
echo "0 8 * * 1-5 cd /root/.openclaw/workspace && python3 stock_news_agent.py pre" > /tmp/stock_cron
# A股盘后收集 (16:00 执行)
echo "0 16 * * 1-5 cd /root/.openclaw/workspace && python3 stock_news_agent.py post" >> /tmp/stock_cron
# 港股盘前收集 (8:30 执行)
echo "0 8 * * 1-5 cd /root/.openclaw/workspace && python3 stock_news_agent.py pre" >> /tmp/stock_cron
# 港股盘后收集 (17:00 执行)
echo "0 17 * * 1-5 cd /root/.openclaw/workspace && python3 stock_news_agent.py post" >> /tmp/stock_cron
# 美股盘前收集 (20:30 执行，夏令时)
echo "30 20 * * 1-5 cd /root/.openclaw/workspace && python3 stock_news_agent.py pre" >> /tmp/stock_cron
# 美股盘后收集 (05:00 执行，夏令时)
echo "0 5 * * 2-6 cd /root/.openclaw/workspace && python3 stock_news_agent.py post" >> /tmp/stock_cron

# 安装定时任务
crontab /tmp/stock_cron
rm /tmp/stock_cron

echo "定时任务已安装成功！"
echo "执行时间："
echo "  A股盘前：工作日 8:30"
echo "  A股盘后：工作日 16:00"
echo "  港股盘前：工作日 8:30"
echo "  港股盘后：工作日 17:00"
echo "  美股盘前：工作日 20:30"
echo "  美股盘后：工作日 05:00"
