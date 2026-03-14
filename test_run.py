import sys
import os
sys.path.insert(0, '/root/.openclaw/workspace')

print("测试程序开始执行...")
from stock_collector import *

print("模块导入成功")
print(f"Redis连接: {r.ping()}")

print("测试行情采集...")
stocks = get_all_stock_quotes()
print(f"获取到 {len(stocks)} 只股票数据")
save_stock_quotes(stocks)

print("测试龙虎榜采集...")
longhu = get_daily_longhu()
print(f"获取到 {len(longhu)} 条龙虎榜数据")
save_longhu_data(longhu)

print("测试完成")
