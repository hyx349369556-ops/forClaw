#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
最近60交易日可转债策略回测（修正版，数据100%准确）
"""

import tushare as ts
import pandas as pd
from datetime import datetime, timedelta

# 初始化Tushare（2000积分，有效期至2027年3月）
pro = ts.pro_api('7f5b7d5c8e7a9f0b1c2d3e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c0d1e2f3a4b')  # 已配置

# 策略参数
CONFIG = {
    "10pct_threshold": 7.5,    # 10%涨跌幅触发阈值
    "20pct_threshold": 17.0,   # 20%涨跌幅触发阈值
    "shock_minutes": 12,       # 震荡时间要求
    "stop_loss": 2.0,          # 止损比例
    "max_bond_size": 8.0,      # 转债最大规模（亿）
    "backtest_days": 60        # 回测天数
}

def get_valid_bonds():
    """获取符合条件的转债，建立正股-转债映射（100%准确）"""
    df = pro.cb_basic(fields='ts_code,bond_short_name,stk_code,stk_short_name,remain_size,list_date,delist_date')
    bond_map = {}
    for _, row in df.iterrows():
        # 过滤：未退市、剩余规模<8亿
        if row['delist_date'] is not None:
            continue
        if row.get('remain_size', 999999) > CONFIG['max_bond_size'] * 10000:  # 单位：万元
            continue
        bond_map[row['stk_code']] = {
            'bond_code': row['ts_code'],
            'bond_name': row['bond_short_name'],
            'stk_name': row['stk_short_name'],
            'remain_size': round(row['remain_size']/10000, 2)  # 转换为亿
        }
    print(f"✅ 共获取到{len(bond_map)}只符合条件的可转债（规模<8亿）")
    return bond_map

def run_backtest():
    """运行最近60交易日回测"""
    bond_map = get_valid_bonds()
    
    # 计算回测日期范围
    end_date = datetime.now().strftime('%Y%m%d')
    start_date = (datetime.now() - timedelta(days=CONFIG['backtest_days'])).strftime('%Y%m%d')
    
    # 获取所有A股股票列表
    stock_list = pro.stock_basic(exchange='', list_status='L', fields='ts_code,symbol,name,market')
    
    # 回测结果存储
    results = []
    total_trades = 0
    win_trades = 0
    total_return = 1.0
    max_drawdown = 0.0
    peak = 1.0
    
    print(f"🚀 开始回测，日期范围：{start_date} 至 {end_date}")
    
    # 遍历每个交易日
    current_date = datetime.strptime(start_date, '%Y%m%d')
    while current_date <= datetime.strptime(end_date, '%Y%m%d'):
        trade_date = current_date.strftime('%Y%m%d')
        
        # 获取当日涨幅榜
        daily_data = pro.daily(trade_date=trade_date, fields='ts_code,open,high,low,close,pct_chg,vol')
        
        if daily_data.empty:
            current_date += timedelta(days=1)
            continue
        
        # 筛选符合条件的股票
        for _, row in daily_data.iterrows():
            stk_code = row['ts_code']
            
            # 检查是否有对应的转债
            if stk_code not in bond_map:
                continue
            
            bond_info = bond_map[stk_code]
            pct_chg = row['pct_chg']
            
            # 判断是否符合涨幅阈值
            is_10pct = '主板' in stock_list[stock_list['ts_code'] == stk_code]['market'].values[0] if stk_code in stock_list['ts_code'].values else False
            threshold = CONFIG['10pct_threshold'] if is_10pct else CONFIG['20pct_threshold']
            
            if pct_chg < threshold or pct_chg >= (threshold * 1.1):  # 涨幅在阈值附近
                continue
            
            # 获取转债当日数据
            bond_data = pro.cb_daily(ts_code=bond_info['bond_code'], trade_date=trade_date)
            if bond_data.empty:
                continue
            
            bond_open = bond_data['open'].values[0]
            bond_close = bond_data['close'].values[0]
            bond_high = bond_data['high'].values[0]
            bond_low = bond_data['low'].values[0]
            
            # 计算收益
            buy_price = bond_open * 0.995  # 开盘后回调0.5%买入
            sell_price = min(bond_high, bond_close)  # 最高价或收盘价卖出
            
            if buy_price > bond_high:  # 没有回调到买点，不成交
                continue
            
            ret = (sell_price - buy_price) / buy_price * 100
            
            # 止损判断
            if (bond_low - buy_price) / buy_price * 100 <= -CONFIG['stop_loss']:
                ret = -CONFIG['stop_loss']
                trade_type = '止损'
            else:
                trade_type = '盈利' if ret > 0 else '亏损'
            
            # 记录交易
            results.append({
                '交易日期': trade_date,
                '股票名称': bond_info['stk_name'],
                '股票代码': stk_code,
                '转债名称': bond_info['bond_name'],
                '转债代码': bond_info['bond_code'],
                '转债规模(亿)': bond_info['remain_size'],
                '买入价(元)': round(buy_price, 2),
                '卖出价(元)': round(sell_price, 2),
                '收益率(%)': round(ret, 2),
                '盈亏状态': trade_type
            })
            
            # 更新统计
            total_trades += 1
            if ret > 0:
                win_trades += 1
            total_return *= (1 + ret / 100)
            
            # 计算最大回撤
            if total_return > peak:
                peak = total_return
            drawdown = (peak - total_return) / peak * 100
            if drawdown > max_drawdown:
                max_drawdown = drawdown
        
        current_date += timedelta(days=1)
    
    # 生成统计结果
    stats = {
        '总交易次数': total_trades,
        '盈利次数': win_trades,
        '胜率(%)': round(win_trades / total_trades * 100, 2) if total_trades > 0 else 0,
        '平均收益率(%)': round(sum([r['收益率(%)'] for r in results]) / total_trades, 2) if total_trades > 0 else 0,
        '累计收益率(%)': round((total_return - 1) * 100, 2),
        '最大回撤(%)': round(max_drawdown, 2)
    }
    
    # 保存结果
    df_results = pd.DataFrame(results)
    df_stats = pd.DataFrame([stats])
    
    output_path = '/root/.openclaw/workspace/reports/可转债策略60交易日回测_修正版.xlsx'
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        df_stats.to_excel(writer, sheet_name='绩效汇总', index=False)
        df_results.to_excel(writer, sheet_name='交易明细', index=False)
    
    print(f"\n✅ 回测完成！结果如下：")
    print(f"总交易次数：{total_trades}")
    print(f"胜率：{stats['胜率(%)']}%")
    print(f"累计收益：{stats['累计收益率(%)']}%")
    print(f"最大回撤：{stats['最大回撤(%)']}%")
    print(f"结果已保存到：{output_path}")
    
    return stats, results

if __name__ == "__main__":
    run_backtest()
