#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
可转债套利策略监控程序
策略逻辑：正股涨停预期套利
"""

import time
import json
import requests
import tushare as ts
import pandas as pd
from datetime import datetime
from typing import List, Dict, Optional

# 初始化Tushare
pro = ts.pro_api()

# 配置
CONFIG = {
    "10pct_threshold": 8.0,    # 10%涨跌幅股票的触发阈值
    "20pct_threshold": 17.5,   # 20%涨跌幅股票的触发阈值
    "shock_minutes": 10,       # 最低震荡时间要求
    "max_shock_minutes": 20,   # 最长震荡时间，超过则放弃
    "stop_loss_pct": 2.0,      # 止损比例
    "max_bond_size": 8.0,      # 可转债最大规模（亿），超过的排除
    "preferred_industries": ["小金属", "贵金属", "石油加工", "化工原料"],  # 优先监控的行业
    "scan_interval": 60,       # 扫描间隔（秒）
    "feishu_webhook": "",      # 飞书通知webhook（后续配置）
}

# 全局变量
stock_bond_map = {}  # 正股代码 -> 转债信息映射
shock_stocks = {}    # 正在震荡的股票记录 {ts_code: {start_time, high, low}}
sent_signals = set() # 已经发送过的信号，避免重复发送

def get_convertible_bond_list() -> Dict:
    """获取可转债列表，建立正股和转债的映射"""
    print("正在获取可转债列表...")
    try:
        # 获取所有可转债
        df = pro.cb_basic()
        bond_map = {}
        for _, row in df.iterrows():
            if row['list_date'] and row['delist_date'] is None:
                # 过滤规模超过限制的转债
                if row.get('remain_size', 999) > CONFIG['max_bond_size'] * 10000:  # 转换为万元
                    continue
                bond_map[row['stk_code']] = {
                    'bond_code': row['ts_code'],
                    'bond_name': row['bond_short_name'],
                    'conversion_price': row['conv_price'],
                    'remain_size': row.get('remain_size', 0) / 10000  # 转换为亿
                }
        print(f"获取到{len(bond_map)}只上市交易的可转债")
        return bond_map
    except Exception as e:
        print(f"获取可转债列表失败: {e}")
        return {}

def get_realtime_quotes(codes: List[str]) -> pd.DataFrame:
    """获取股票实时行情"""
    try:
        # 腾讯财经接口获取实时行情
        code_str = ",".join([f"sh{code[:6]}" if code.startswith("6") else f"sz{code[:6]}" for code in codes])
        url = f"http://qt.gtimg.cn/q={code_str}"
        response = requests.get(url, timeout=10)
        response.encoding = "gbk"
        
        quotes = []
        for line in response.text.split("\n"):
            line = line.strip()
            if not line:
                continue
            parts = line.split("~")
            if len(parts) < 30:
                continue
            ts_code = f"{parts[2][2:]}.SH" if parts[2].startswith("sh") else f"{parts[2][2:]}.SZ"
            quotes.append({
                "ts_code": ts_code,
                "name": parts[1],
                "price": float(parts[3]),
                "change_pct": float(parts[32]),
                "high": float(parts[33]),
                "low": float(parts[34]),
                "volume": int(parts[36]),
                "turnover": float(parts[37]),
                "time": parts[30]
            })
        return pd.DataFrame(quotes)
    except Exception as e:
        print(f"获取实时行情失败: {e}")
        return pd.DataFrame()

def get_bond_realtime_quote(bond_code: str) -> Optional[Dict]:
    """获取可转债实时行情"""
    try:
        code = bond_code[:6]
        url = f"http://qt.gtimg.cn/q={code}"
        response = requests.get(url, timeout=5)
        response.encoding = "gbk"
        parts = response.text.split("~")
        if len(parts) < 30:
            return None
        return {
            "price": float(parts[3]),
            "change_pct": float(parts[32]),
            "high": float(parts[33]),
            "low": float(parts[34])
        }
    except Exception as e:
        print(f"获取转债{bond_code}行情失败: {e}")
        return None

def is_strong_shock(quote: Dict, prev_quotes: List[Dict]) -> bool:
    """判断是否属于强势震荡"""
    ts_code = quote['ts_code']
    change_pct = quote['change_pct']
    
    # 判断涨跌幅阈值
    is_10pct = ts_code.startswith(("60", "00"))  # 主板10%涨跌幅
    is_20pct = ts_code.startswith(("30", "68"))  # 创业板/科创板20%涨跌幅
    
    if is_10pct and not (CONFIG['10pct_threshold'] <= change_pct < 10):
        return False
    if is_20pct and not (CONFIG['20pct_threshold'] <= change_pct < 20):
        return False
    
    # 判断震荡幅度（在阈值上下1%范围内波动）
    threshold = CONFIG['10pct_threshold'] if is_10pct else CONFIG['20pct_threshold']
    if abs(change_pct - threshold) > 1.0:
        return False
    
    # 判断成交量放大（比5分钟均量放大30%以上）
    # 简化判断，先只看涨幅和位置
    return True

def send_signal(stock_info: Dict, bond_info: Dict):
    """发送交易信号"""
    signal_id = f"{stock_info['ts_code']}_{datetime.now().strftime('%Y%m%d')}"
    if signal_id in sent_signals:
        return
    
    message = f"""
🚨 【可转债套利信号触发】
📈 正股名称：{stock_info['name']}
📊 当前涨幅：{stock_info['change_pct']:.2f}%
⌛ 震荡时间：{int((time.time() - shock_stocks[stock_info['ts_code']]['start_time'])/60)}分钟
💹 对应转债：{bond_info['bond_name']}
💴 转债现价：{bond_info['price']:.2f}元
🛒 建议买入价：{bond_info['price'] * 0.995:.2f}元（下方0.5%挂单）
🛑 止损价：{bond_info['price'] * (1 - CONFIG['stop_loss_pct']/100):.2f}元（亏损2%无条件止损）
    """
    print(message)
    
    # 后续接入飞书推送
    sent_signals.add(signal_id)

def main():
    """主监控循环"""
    global stock_bond_map
    global shock_stocks
    
    print("="*60)
    print("可转债套利策略监控程序启动")
    print(f"启动时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"10%阈值：{CONFIG['10pct_threshold']}%，20%阈值：{CONFIG['20pct_threshold']}%")
    print("="*60)
    
    # 初始化可转债映射
    stock_bond_map = get_convertible_bond_list()
    if not stock_bond_map:
        print("可转债列表获取失败，程序退出")
        return
    
    # 获取所有有可转债的正股代码
    stock_codes = list(stock_bond_map.keys())
    print(f"监控标的数量：{len(stock_codes)}只正股")
    
    while True:
        try:
            now = datetime.now()
            # 只在交易时间运行
            if not (9:30 <= now.hour * 60 + now.minute <= 11:30 or 13:00 <= now.hour * 60 + now.minute <= 15:00):
                print(f"非交易时间，{now.strftime('%H:%M:%S')}，休息中...")
                time.sleep(60)
                continue
            
            print(f"\n[{now.strftime('%H:%M:%S')}] 开始扫描...")
            
            # 获取实时行情
            quotes_df = get_realtime_quotes(stock_codes)
            if quotes_df.empty:
                print("行情获取失败，跳过本次扫描")
                time.sleep(CONFIG['scan_interval'])
                continue
            
            # 筛选有可转债的正股
            quotes_df = quotes_df[quotes_df['ts_code'].isin(stock_bond_map.keys())]
            print(f"获取到{len(quotes_df)}只正股行情")
            
            current_shock = set()
            
            # 检查每只股票
            for _, quote in quotes_df.iterrows():
                ts_code = quote['ts_code']
                change_pct = quote['change_pct']
                
                # 判断是否符合强势震荡条件
                if is_strong_shock(quote, []):
                    current_shock.add(ts_code)
                    
                    # 记录首次进入震荡区间的时间
                    if ts_code not in shock_stocks:
                        shock_stocks[ts_code] = {
                            'start_time': time.time(),
                            'high': quote['high'],
                            'low': quote['low']
                        }
                        print(f"✅ {quote['name']}({ts_code}) 进入震荡区间，涨幅{change_pct:.2f}%")
                    else:
                        # 更新高低点
                        shock_stocks[ts_code]['high'] = max(shock_stocks[ts_code]['high'], quote['high'])
                        shock_stocks[ts_code]['low'] = min(shock_stocks[ts_code]['low'], quote['low'])
                        
                        # 检查震荡时间
                        shock_duration = time.time() - shock_stocks[ts_code]['start_time']
                        shock_minutes = int(shock_duration / 60)
                        
                        if CONFIG['shock_minutes'] <= shock_minutes < CONFIG['max_shock_minutes']:
                            # 符合条件，获取转债行情
                            bond_info = stock_bond_map[ts_code]
                            bond_quote = get_bond_realtime_quote(bond_info['bond_code'])
                            if bond_quote:
                                bond_info.update(bond_quote)
                                send_signal(quote, bond_info)
                        elif shock_minutes >= CONFIG['max_shock_minutes']:
                            # 震荡时间过长，移除
                            print(f"❌ {quote['name']}({ts_code}) 震荡时间超过{CONFIG['max_shock_minutes']}分钟，放弃")
                            del shock_stocks[ts_code]
            
            # 移除不再符合条件的股票
            to_remove = [code for code in shock_stocks if code not in current_shock]
            for code in to_remove:
                stock_name = quotes_df[quotes_df['ts_code'] == code]['name'].iloc[0] if code in quotes_df['ts_code'].values else code
                print(f"❌ {stock_name}({code}) 离开震荡区间")
                del shock_stocks[code]
            
            print(f"当前震荡标的数量：{len(shock_stocks)}只")
            time.sleep(CONFIG['scan_interval'])
            
        except KeyboardInterrupt:
            print("\n程序被用户中断")
            break
        except Exception as e:
            print(f"主循环异常: {e}")
            time.sleep(CONFIG['scan_interval'])

if __name__ == "__main__":
    main()
