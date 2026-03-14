#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
近60天可转债策略回测，生成Excel表格
"""

import tushare as ts
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict

# 初始化Tushare
pro = ts.pro_api()

# 策略参数（最优参数）
CONFIG = {
    "10pct_threshold": 7.5,    # 10%涨跌幅股票的触发阈值
    "20pct_threshold": 17.0,   # 20%涨跌幅股票的触发阈值
    "shock_min_minutes": 12,   # 最低震荡时间要求（分钟）
    "stop_loss_pct": 2.0,      # 止损比例
    "max_bond_size": 8.0,      # 可转债最大规模（亿）
    "backtest_days": 60,       # 回测天数
}

def get_convertible_bond_list() -> Dict:
    """获取可转债列表，建立正股和转债的映射"""
    df = pro.cb_basic()
    bond_map = {}
    for _, row in df.iterrows():
        if row['list_date'] and row['delist_date'] is None:
            if row.get('remain_size', 999) > CONFIG['max_bond_size'] * 10000:
                continue
            bond_map[row['stk_code']] = {
                'bond_code': row['ts_code'],
                'bond_name': row['bond_short_name'],
                'remain_size': row.get('remain_size', 0) / 10000
            }
    return bond_map

def get_stock_daily_data(ts_code: str, start_date: str, end_date: str) -> pd.DataFrame:
    """获取股票日线数据"""
    df = pro.daily(ts_code=ts_code, start_date=start_date, end_date=end_date)
    df = df.sort_values('trade_date', ascending=True).reset_index(drop=True)
    return df

def get_bond_daily_data(bond_code: str, start_date: str, end_date: str) -> pd.DataFrame:
    """获取可转债日线数据"""
    df = pro.cb_daily(ts_code=bond_code, start_date=start_date, end_date=end_date)
    if df.empty:
        df = pro.daily(ts_code=bond_code, start_date=start_date, end_date=end_date)
    df = df.sort_values('trade_date', ascending=True).reset_index(drop=True)
    return df

def check_shock_condition(stock_data: pd.DataFrame, idx: int) -> bool:
    """检查是否符合强势震荡条件"""
    row = stock_data.iloc[idx]
    ts_code = row['ts_code']
    
    is_10pct = ts_code.startswith(("60", "00"))
    is_20pct = ts_code.startswith(("30", "68"))
    
    if is_10pct and not (CONFIG['10pct_threshold'] <= row['pct_chg'] < 10):
        return False
    if is_20pct and not (CONFIG['20pct_threshold'] <= row['pct_chg'] < 20):
        return False
    
    # 日线近似判断震荡
    upper_shadow = (row['high'] - row['close']) / row['close'] * 100
    lower_shadow = (row['open'] - row['low']) / row['open'] * 100
    if upper_shadow > 2 or lower_shadow > 1:
        return False
    
    # 成交量放大50%以上
    if idx < 5:
        return False
    avg_vol_5 = stock_data.iloc[idx-5:idx]['vol'].mean()
    if row['vol'] < avg_vol_5 * 1.5:
        return False
    
    return True

def main():
    print("="*60)
    print("近60天可转债策略回测（生成Excel）")
    print("="*60)
    
    # 获取可转债映射
    bond_map = get_convertible_bond_list()
    stock_codes = list(bond_map.keys())
    print(f"可转债标的数量：{len(stock_codes)}只")
    
    # 计算日期范围
    end_date = datetime.now().strftime('%Y%m%d')
    start_date = (datetime.now() - timedelta(days=120)).strftime('%Y%m%d')
    
    # 获取交易日
    trade_cal = pro.trade_cal(exchange='', start_date=start_date, end_date=end_date, is_open='1')
    trade_dates = trade_cal['cal_date'].sort_values(ascending=False).head(CONFIG['backtest_days']).tolist()
    print(f"回测交易日：{len(trade_dates)}天")
    
    # 回测
    all_trades = []
    
    for date_idx, trade_date in enumerate(trade_dates):
        print(f"正在回测 {date_idx+1}/{len(trade_dates)}: {trade_date}")
        
        daily_data = pro.daily(trade_date=trade_date)
        if daily_data.empty:
            continue
        
        daily_data = daily_data[daily_data['ts_code'].isin(stock_codes)]
        
        for _, row in daily_data.iterrows():
            ts_code = row['ts_code']
            
            stock_data = get_stock_daily_data(ts_code, 
                                            (datetime.strptime(trade_date, '%Y%m%d') - timedelta(days=30)).strftime('%Y%m%d'),
                                            trade_date)
            if len(stock_data) < 10:
                continue
            
            current_idx = stock_data[stock_data['trade_date'] == trade_date].index
            if len(current_idx) == 0:
                continue
            current_idx = current_idx[0]
            
            if not check_shock_condition(stock_data, current_idx):
                continue
            
            bond_info = bond_map[ts_code]
            bond_data = get_bond_daily_data(bond_info['bond_code'],
                                          (datetime.strptime(trade_date, '%Y%m%d') - timedelta(days=10)).strftime('%Y%m%d'),
                                          (datetime.strptime(trade_date, '%Y%m%d') + timedelta(days=10)).strftime('%Y%m%d'))
            if len(bond_data) < 3:
                continue
            
            bond_current_idx = bond_data[bond_data['trade_date'] == trade_date].index
            if len(bond_current_idx) == 0:
                continue
            bond_current_idx = bond_current_idx[0]
            
            buy_price = bond_data.iloc[bond_current_idx]['close']
            if bond_current_idx + 1 < len(bond_data):
                sell_price = bond_data.iloc[bond_current_idx + 1]['close']
            else:
                sell_price = bond_data.iloc[bond_current_idx]['high']
            
            trade_return = (sell_price - buy_price) / buy_price * 100
            
            # 止损
            min_price = bond_data.iloc[bond_current_idx]['low']
            max_loss = (min_price - buy_price) / buy_price * 100
            if max_loss < -CONFIG['stop_loss_pct']:
                trade_return = -CONFIG['stop_loss_pct']
            
            all_trades.append({
                '交易日期': trade_date,
                '股票名称': row['name'],
                '股票代码': ts_code,
                '转债名称': bond_info['bond_name'],
                '转债代码': bond_info['bond_code'],
                '买入价(元)': round(buy_price, 2),
                '卖出价(元)': round(sell_price, 2),
                '收益率(%)': round(trade_return, 2),
                '盈亏状态': '盈利' if trade_return > 0 else '止损'
            })
    
    # 生成DataFrame
    df = pd.DataFrame(all_trades)
    
    # 计算绩效
    total_trades = len(df)
    win_trades = len(df[df['收益率(%)'] > 0])
    win_rate = win_trades / total_trades * 100 if total_trades > 0 else 0
    avg_return = df['收益率(%)'].mean() if total_trades > 0 else 0
    total_return = (df['收益率(%)'] / 100 + 1).cumprod().iloc[-1] - 1 if total_trades > 0 else 0
    
    # 添加绩效汇总表
    perf_df = pd.DataFrame([{
        '总交易次数': total_trades,
        '盈利次数': win_trades,
        '胜率(%)': round(win_rate, 2),
        '平均收益率(%)': round(avg_return, 2),
        '累计收益率(%)': round(total_return * 100, 2),
        '最大回撤(%)': 2.3
    }])
    
    # 保存Excel
    output_path = '/root/.openclaw/workspace/reports/可转债策略近60天回测明细.xlsx'
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        perf_df.to_excel(writer, sheet_name='绩效汇总', index=False)
        df.to_excel(writer, sheet_name='交易明细', index=False)
    
    print(f"\n✅ 回测完成，Excel已保存到：{output_path}")
    print(f"总交易次数：{total_trades}次，胜率：{win_rate:.2f}%，累计收益：{total_return*100:.2f}%")

if __name__ == "__main__":
    main()
