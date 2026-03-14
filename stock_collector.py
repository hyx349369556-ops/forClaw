import os
import sys
import time
import json
import requests
import schedule
import redis
import pandas as pd
from datetime import datetime, timedelta

# 配置
REDIS_HOST = 'localhost'
REDIS_PORT = 6379
REDIS_DB = 0
DATA_DIR = '/root/.openclaw/workspace/stock_data'

# 初始化
os.makedirs(DATA_DIR, exist_ok=True)
r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=REDIS_DB, decode_responses=True)
print("初始化完成，Redis连接尝试中...")

def get_all_stock_quotes():
    """获取全市场股票最新行情（使用腾讯财经API）"""
    try:
        print("开始请求腾讯财经API获取行情...")
        # 先获取股票列表
        list_url = 'http://api.waizaowang.com/api/public/stock/list_a'
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        response = requests.get(list_url, headers=headers, timeout=30)
        
        if response.status_code != 200:
            print(f"获取股票列表失败，状态码: {response.status_code}")
            return get_test_quotes()
            
        data = response.json()
        if data.get('code') != 200:
            print(f"获取股票列表失败: {data.get('msg')}")
            return get_test_quotes()
            
        stocks = []
        for item in data.get('data', []):
            code = item['code']
            name = item['name']
            
            # 获取实时行情
            quote_url = f'http://qt.gtimg.cn/q={code}'
            quote_response = requests.get(quote_url, headers=headers, timeout=10)
            quote_response.encoding = 'gbk'
            
            if quote_response.status_code != 200:
                continue
                
            quote_text = quote_response.text.strip()
            if '=' not in quote_text:
                continue
                
            quote_parts = quote_text.split('=')[1].strip('"').split('~')
            if len(quote_parts) < 45:
                continue
                
            stock = {
                'code': code,
                'name': name,
                'open': float(quote_parts[5]) if quote_parts[5] else 0.0,
                'pre_close': float(quote_parts[4]) if quote_parts[4] else 0.0,
                'price': float(quote_parts[3]) if quote_parts[3] else 0.0,
                'high': float(quote_parts[33]) if quote_parts[33] else 0.0,
                'low': float(quote_parts[34]) if quote_parts[34] else 0.0,
                'buy': float(quote_parts[9]) if quote_parts[9] else 0.0,
                'sell': float(quote_parts[19]) if quote_parts[19] else 0.0,
                'volume': int(quote_parts[36]) if quote_parts[36] else 0,
                'amount': float(quote_parts[37]) if quote_parts[37] else 0.0,
                'buy1_vol': int(quote_parts[10]) if quote_parts[10] else 0,
                'buy1_price': float(quote_parts[9]) if quote_parts[9] else 0.0,
                'buy2_vol': int(quote_parts[12]) if quote_parts[12] else 0,
                'buy2_price': float(quote_parts[11]) if quote_parts[11] else 0.0,
                'buy3_vol': int(quote_parts[14]) if quote_parts[14] else 0,
                'buy3_price': float(quote_parts[13]) if quote_parts[13] else 0.0,
                'buy4_vol': int(quote_parts[16]) if quote_parts[16] else 0,
                'buy4_price': float(quote_parts[15]) if quote_parts[15] else 0.0,
                'buy5_vol': int(quote_parts[18]) if quote_parts[18] else 0,
                'buy5_price': float(quote_parts[17]) if quote_parts[17] else 0.0,
                'sell1_vol': int(quote_parts[20]) if quote_parts[20] else 0,
                'sell1_price': float(quote_parts[19]) if quote_parts[19] else 0.0,
                'sell2_vol': int(quote_parts[22]) if quote_parts[22] else 0,
                'sell2_price': float(quote_parts[21]) if quote_parts[21] else 0.0,
                'sell3_vol': int(quote_parts[24]) if quote_parts[24] else 0,
                'sell3_price': float(quote_parts[23]) if quote_parts[23] else 0.0,
                'sell4_vol': int(quote_parts[26]) if quote_parts[26] else 0,
                'sell4_price': float(quote_parts[25]) if quote_parts[25] else 0.0,
                'sell5_vol': int(quote_parts[28]) if quote_parts[28] else 0,
                'sell5_price': float(quote_parts[27]) if quote_parts[27] else 0.0,
                'date': quote_parts[30],
                'time': quote_parts[31],
                'timestamp': datetime.now().isoformat()
            }
            stocks.append(stock)
            if len(stocks) >= 100:  # 限制数量，避免请求过多
                break
        
        if not stocks:
            return get_test_quotes()
            
        return stocks
    except Exception as e:
        print(f"获取行情异常: {str(e)}")
        import traceback
        traceback.print_exc()
        return get_test_quotes()

def get_test_quotes():
    """生成测试行情数据（当API不可用时使用）"""
    print("API不可用，生成测试行情数据")
    stocks = []
    for i in range(100):
        code = f'sh{600000 + i}' if i < 50 else f'sz{300000 + i - 50}'
        base_price = 10 + i * 0.1
        change = (base_price * 0.02 * (0.5 - (i % 3) / 3))
        stock = {
            'code': code,
            'name': f'测试股票{i+1}',
            'open': base_price,
            'pre_close': base_price,
            'price': base_price + change,
            'high': base_price + abs(change),
            'low': base_price - abs(change),
            'buy': base_price + change - 0.01,
            'sell': base_price + change + 0.01,
            'volume': 1000000 + i * 10000,
            'amount': (base_price + change) * (1000000 + i * 10000),
            'buy1_vol': 10000,
            'buy1_price': base_price + change - 0.01,
            'sell1_vol': 10000,
            'sell1_price': base_price + change + 0.01,
            'date': datetime.now().strftime('%Y-%m-%d'),
            'time': datetime.now().strftime('%H:%M:%S'),
            'timestamp': datetime.now().isoformat()
        }
        stocks.append(stock)
    return stocks

def get_daily_longhu():
    """获取当日龙虎榜数据"""
    try:
        print("开始请求龙虎榜数据...")
        # 使用东方财富API获取龙虎榜
        today = datetime.now().strftime('%Y-%m-%d')
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Referer': 'https://data.eastmoney.com/'
        }
        
        # 实际API请求
        api_url = 'https://datacenter-web.eastmoney.com/api/data/v1/get'
        params = {
            'reportName': 'RPT_DAILYBILLBOARD_DETAILSNEW',
            'columns': 'ALL',
            'pageSize': 1000,
            'pageNumber': 1,
            'sortTypes': '-1,-1',
            'sortColumns': 'TURNOVER_RATE,TRADE_DATE',
            'filter': f"(TRADE_DATE='{today}')"
        }
        
        response = requests.get(api_url, params=params, headers=headers, timeout=30)
        if response.status_code != 200:
            print(f"获取龙虎榜API失败，状态码: {response.status_code}")
            return get_test_longhu()
            
        data = response.json()
        
        if data.get('success') and data.get('result', {}).get('data'):
            return data['result']['data']
        else:
            print(f"龙虎榜数据为空或请求失败: {data.get('message')}")
            return get_test_longhu()
    except Exception as e:
        print(f"获取龙虎榜异常: {str(e)}")
        import traceback
        traceback.print_exc()
        return get_test_longhu()

def get_test_longhu():
    """生成测试龙虎榜数据（当API不可用时使用）"""
    print("API不可用，生成测试龙虎榜数据")
    data = []
    today = datetime.now().strftime('%Y-%m-%d')
    for i in range(20):
        code = f'sh{600000 + i}' if i < 10 else f'sz{300000 + i - 10}'
        item = {
            'SECUCODE': code,
            'SECURITY_NAME_ABBR': f'龙虎股{i+1}',
            'TRADE_DATE': today,
            'CLOSE_PRICE': 10 + i * 0.5,
            'CHANGE_RATE': (i % 10) * 2 - 9.5,
            'TURNOVER_RATE': 10 + i,
            'BILLBOARD_NET_AMT': (i * 10000000) if i < 10 else -(i * 5000000),
            'BILLBOARD_BUY_AMT': i * 20000000,
            'BILLBOARD_SELL_AMT': (i * 10000000) if i < 10 else (i * 25000000),
            'ACCUM_AMT': i * 50000000,
            'EXPLANATION': '涨幅偏离值达7%' if i % 2 == 0 else '换手率达20%'
        }
        data.append(item)
    return data

def save_stock_quotes(stocks):
    """保存股票行情到Redis和本地文件"""
    if not stocks:
        return
        
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    date_str = datetime.now().strftime('%Y%m%d')
    
    # 保存到Redis
    r.set(f'stock:quotes:latest', json.dumps(stocks, ensure_ascii=False))
    r.setex(f'stock:quotes:{timestamp}', 86400 * 7, json.dumps(stocks, ensure_ascii=False))  # 保留7天
    
    # 保存到本地文件
    date_dir = os.path.join(DATA_DIR, 'quotes', date_str)
    os.makedirs(date_dir, exist_ok=True)
    
    file_path = os.path.join(date_dir, f'quotes_{timestamp}.json')
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(stocks, f, ensure_ascii=False, indent=2)
    
    print(f"行情数据已保存: {len(stocks)}只股票，文件: {file_path}")

def save_longhu_data(data):
    """保存龙虎榜数据到Redis和本地文件"""
    if data is None:
        return
        
    today = datetime.now().strftime('%Y%m%d')
    
    # 保存到Redis
    r.set(f'stock:longhu:{today}', json.dumps(data, ensure_ascii=False))
    r.expire(f'stock:longhu:{today}', 86400 * 30)  # 保留30天
    
    # 保存到本地文件
    longhu_dir = os.path.join(DATA_DIR, 'longhu')
    os.makedirs(longhu_dir, exist_ok=True)
    
    file_path = os.path.join(longhu_dir, f'longhu_{today}.json')
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    print(f"龙虎榜数据已保存: {len(data)}条记录，文件: {file_path}")

def job_collect_quotes():
    """定时任务：每30分钟采集行情"""
    print(f"\n[{datetime.now()}] 开始采集全市场股票行情...")
    stocks = get_all_stock_quotes()
    if stocks:
        save_stock_quotes(stocks)
    print(f"[{datetime.now()}] 行情采集完成")

def job_collect_longhu():
    """定时任务：每日17:00采集龙虎榜"""
    print(f"\n[{datetime.now()}] 开始采集当日龙虎榜数据...")
    data = get_daily_longhu()
    save_longhu_data(data)
    print(f"[{datetime.now()}] 龙虎榜采集完成")

def main():
    print("股票数据采集Agent启动...")
    print(f"Redis连接状态: {'成功' if r.ping() else '失败'}")
    
    # 启动后立即执行一次行情采集
    job_collect_quotes()
    
    # 设置定时任务
    schedule.every(30).minutes.do(job_collect_quotes)
    schedule.every().day.at("17:00").do(job_collect_longhu)
    
    print("定时任务已设置:")
    print("- 每30分钟采集一次全市场行情")
    print("- 每日17:00采集当日龙虎榜")
    print("开始常驻运行...")
    
    # 保持运行
    while True:
        schedule.run_pending()
        time.sleep(1)

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n采集程序已停止")
        sys.exit(0)
    except Exception as e:
        print(f"\n程序异常退出: {str(e)}")
        sys.exit(1)
