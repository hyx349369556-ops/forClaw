#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
盘后倍量异动股票监控脚本
每个工作日15:30自动运行，筛选倍量异动股票并调用AI分析大涨原因
"""

import tushare as ts
import pandas as pd
import requests
import json
from datetime import datetime, timedelta
from typing import List, Dict

# 初始化Tushare
pro = ts.pro_api()

# 配置
CONFIG = {
    "volume_multiple": 2.0,      # 倍量阈值，成交量是5日均量的2倍以上
    "min_change_pct": 5.0,       # 最低涨幅要求
    "max_change_pct": 10.0,      # 最高涨幅限制（排除涨停的）
    "min_market_value": 20,      # 最小市值（亿），排除太小的票
    "max_market_value": 500,     # 最大市值（亿），排除太大的票
    "top_n": 20,                 # 筛选前N只异动最明显的股票
    "doubao_api_url": "https://api.doubao.com/v1/chat/completions",  # 豆包API地址
    "doubao_api_key": "",         # 豆包API密钥（后续配置）
    "feishu_webhook": "",         # 飞书通知webhook
}

def get_trade_date() -> str:
    """获取最近的交易日"""
    today = datetime.now().strftime('%Y%m%d')
    cal = pro.trade_cal(exchange='', start_date=today, end_date=today, is_open='1')
    if not cal.empty:
        return today
    # 如果今天不是交易日，取最近一个交易日
    cal = pro.trade_cal(exchange='', end_date=today, is_open='1', limit=1)
    return cal.iloc[0]['cal_date']

def get_stock_basic() -> pd.DataFrame:
    """获取股票基础信息（市值、行业等）"""
    df = pro.stock_basic(exchange='', list_status='L', fields='ts_code,symbol,name,industry,market,list_date')
    return df

def get_daily_data(trade_date: str) -> pd.DataFrame:
    """获取当日行情数据"""
    df = pro.daily(trade_date=trade_date)
    return df

def get_daily_basic(trade_date: str) -> pd.DataFrame:
    """获取当日基本面数据（市值、量比等）"""
    df = pro.daily_basic(trade_date=trade_date, fields='ts_code,turnover_rate,volume_ratio,pe,total_mv')
    df['total_mv'] = df['total_mv'] / 10000  # 转换为亿
    return df

def get_volume_ma(ts_code: str, trade_date: str, n: int = 5) -> float:
    """计算N日平均成交量"""
    end_date = (datetime.strptime(trade_date, '%Y%m%d') - timedelta(days=1)).strftime('%Y%m%d')
    start_date = (datetime.strptime(trade_date, '%Y%m%d') - timedelta(days=20)).strftime('%Y%m%d')
    df = pro.daily(ts_code=ts_code, start_date=start_date, end_date=end_date, fields='trade_date,vol')
    if len(df) < n:
        return 0
    return df['vol'].head(n).mean()

def analyze_stock_with_ai(stock_info: Dict) -> str:
    """调用豆包AI分析股票大涨原因"""
    if not CONFIG['doubao_api_key']:
        return "【AI分析待配置】请先配置豆包API密钥"
    
    prompt = f"""
请分析以下股票今日大涨的可能原因：
股票名称：{stock_info['name']}
股票代码：{stock_info['ts_code']}
所属行业：{stock_info['industry']}
今日涨幅：{stock_info['pct_chg']:.2f}%
今日成交量：{stock_info['vol']:.2f}手
5日平均成交量：{stock_info['vol_ma5']:.2f}手
成交量倍数：{stock_info['vol_multiple']:.2f}倍
当前市值：{stock_info['total_mv']:.2f}亿
换手率：{stock_info['turnover_rate']:.2f}%
量比：{stock_info['volume_ratio']:.2f}

请从行业政策、公司新闻、资金面、技术面等角度分析可能的上涨原因，总结成3-5点，简洁明了。
    """
    
    headers = {
        "Authorization": f"Bearer {CONFIG['doubao_api_key']}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": "doubao-pro",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7,
        "max_tokens": 500
    }
    
    try:
        response = requests.post(CONFIG['doubao_api_url'], headers=headers, json=payload, timeout=30)
        if response.status_code == 200:
            result = response.json()
            return result['choices'][0]['message']['content'].strip()
        else:
            return f"AI分析失败，状态码：{response.status_code}"
    except Exception as e:
        return f"AI分析异常：{str(e)}"

def main():
    """主函数"""
    print("="*80)
    print("盘后倍量异动股票监控程序启动")
    print(f"启动时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80)
    
    # 获取交易日
    trade_date = get_trade_date()
    print(f"当前分析交易日：{trade_date}")
    
    # 获取基础数据
    print("正在获取股票基础数据...")
    basic_df = get_stock_basic()
    print(f"获取到{len(basic_df)}只上市股票")
    
    print("正在获取当日行情数据...")
    daily_df = get_daily_data(trade_date)
    print(f"获取到{len(daily_df)}只股票当日行情")
    
    print("正在获取当日基本面数据...")
    basic_daily_df = get_daily_basic(trade_date)
    print(f"获取到{len(basic_daily_df)}只股票基本面数据")
    
    # 合并数据
    print("正在合并数据...")
    merged_df = pd.merge(daily_df, basic_daily_df, on='ts_code', how='inner')
    merged_df = pd.merge(merged_df, basic_df, on='ts_code', how='inner')
    print(f"合并后有效数据：{len(merged_df)}条")
    
    # 初步筛选
    print("正在筛选倍量异动股票...")
    filtered = []
    for _, row in merged_df.iterrows():
        # 涨幅筛选
        if not (CONFIG['min_change_pct'] <= row['pct_chg'] < CONFIG['max_change_pct']):
            continue
        # 市值筛选
        if not (CONFIG['min_market_value'] <= row['total_mv'] <= CONFIG['max_market_value']):
            continue
        # 排除ST、退市风险股
        if 'ST' in row['name'] or '*ST' in row['name'] or '退' in row['name']:
            continue
        # 排除新股（上市不足6个月）
        if row['list_date'] and (datetime.now() - datetime.strptime(row['list_date'], '%Y%m%d')).days < 180:
            continue
        
        # 计算5日平均成交量
        vol_ma5 = get_volume_ma(row['ts_code'], trade_date, 5)
        if vol_ma5 <= 0:
            continue
        
        vol_multiple = row['vol'] / vol_ma5
        # 倍量筛选
        if vol_multiple < CONFIG['volume_multiple']:
            continue
        
        filtered.append({
            'ts_code': row['ts_code'],
            'symbol': row['symbol'],
            'name': row['name'],
            'industry': row['industry'],
            'pct_chg': row['pct_chg'],
            'close': row['close'],
            'vol': row['vol'],
            'vol_ma5': vol_ma5,
            'vol_multiple': vol_multiple,
            'total_mv': row['total_mv'],
            'turnover_rate': row['turnover_rate'],
            'volume_ratio': row['volume_ratio'],
            'pe': row['pe']
        })
    
    if not filtered:
        print("今日没有符合条件的倍量异动股票")
        return
    
    # 按成交量倍数排序，取前N名
    filtered_df = pd.DataFrame(filtered)
    filtered_df = filtered_df.sort_values('vol_multiple', ascending=False).head(CONFIG['top_n'])
    print(f"筛选出{len(filtered_df)}只倍量异动股票")
    
    # AI分析每只股票
    print("正在调用AI分析上涨原因...")
    results = []
    for idx, row in filtered_df.iterrows():
        print(f"正在分析 {idx+1}/{len(filtered_df)}: {row['name']}")
        ai_analysis = analyze_stock_with_ai(row.to_dict())
        results.append({**row.to_dict(), 'ai_analysis': ai_analysis})
    
    # 生成报告
    print("正在生成报告...")
    report = f"""
🚨 【盘后倍量异动股票分析报告】
📅 日期：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
📊 筛选条件：成交量≥{CONFIG['volume_multiple']}倍5日均量，涨幅{CONFIG['min_change_pct']}%-{CONFIG['max_change_pct']}%，市值{CONFIG['min_market_value']}-{CONFIG['max_market_value']}亿
================================================================
"""
    
    for i, stock in enumerate(results, 1):
        report += f"""
🏆 第{i}名：{stock['name']}({stock['symbol']})
🏭 行业：{stock['industry']}
📈 涨幅：{stock['pct_chg']:.2f}%  收盘价：{stock['close']:.2f}元
📊 成交量：{stock['vol']:.2f}手  5日均量：{stock['vol_ma5']:.2f}手  倍数：{stock['vol_multiple']:.2f}倍
💴 市值：{stock['total_mv']:.2f}亿  换手率：{stock['turnover_rate']:.2f}%  量比：{stock['volume_ratio']:.2f}
🤖 AI分析原因：
{stock['ai_analysis']}
{'='*60}
"""
    
    # 保存报告
    save_path = f"/root/.openclaw/workspace/reports/volume_spurt_{trade_date}.md"
    with open(save_path, 'w', encoding='utf-8') as f:
        f.write(report)
    print(f"报告已保存到：{save_path}")
    
    # 打印报告摘要
    print("\n" + "="*80)
    print("📋 今日倍量异动股票摘要：")
    print(f"{'排名':<3} {'股票名称':<10} {'行业':<10} {'涨幅':<8} {'量能倍数':<8}")
    print("-"*40)
    for i, stock in enumerate(results, 1):
        print(f"{i:<3} {stock['name']:<10} {stock['industry']:<10} {stock['pct_chg']:<8.2f} {stock['vol_multiple']:<8.2f}")
    print("="*80)

if __name__ == "__main__":
    main()
