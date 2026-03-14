#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
可转债套利策略回测程序（优化版）
使用Tushare历史数据验证策略胜率和收益率
"""

import os
import sys
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Tuple
import logging

# 导入公共模块
from config import CONVERTIBLE_BOND_CONFIG, COMMON_CONFIG
from utils import (
    pro, get_trade_dates, get_stock_daily_batch, 
    get_convertible_bond_list, calculate_performance_metrics,
    save_backtest_result, export_to_excel, load_cache, save_cache
)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(COMMON_CONFIG['result_dir'], 'convertible_bond_backtest.log')),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# 策略配置（从公共配置读取）
CONFIG = CONVERTIBLE_BOND_CONFIG

# 检查Tushare Token
if not pro:
    logger.error("Tushare Token未配置，请在.env文件中设置TUSHARE_TOKEN")
    sys.exit(1)

def get_bond_daily_data(bond_code: str, start_date: str, end_date: str) -> pd.DataFrame:
    """获取可转债日线数据，带缓存"""
    cache_key = f"bond_daily_{bond_code}_{start_date}_{end_date}"
    cached = load_cache(cache_key, expire_hours=24)
    if cached is not None:
        return cached
    
    try:
        df = pro.cb_daily(ts_code=bond_code, start_date=start_date, end_date=end_date)
        if df.empty:
            # 如果没有转债日线数据，用通用日线接口
            df = pro.daily(ts_code=bond_code, start_date=start_date, end_date=end_date)
        df = df.sort_values('trade_date', ascending=True).reset_index(drop=True)
        save_cache(cache_key, df)
        return df
    except Exception as e:
        logger.error(f"获取转债{bond_code}数据失败: {e}")
        return pd.DataFrame()

def check_shock_condition(stock_data: pd.DataFrame, idx: int) -> bool:
    """检查是否符合强势震荡条件"""
    row = stock_data.iloc[idx]
    ts_code = row['ts_code']
    
    # 判断涨跌幅阈值
    is_10pct = ts_code.startswith(("60", "00"))  # 主板10%涨跌幅
    is_20pct = ts_code.startswith(("30", "68"))  # 创业板/科创板20%涨跌幅
    
    if is_10pct and not (CONFIG['10pct_threshold'] <= row['pct_chg'] < 10):
        return False
    if is_20pct and not (CONFIG['20pct_threshold'] <= row['pct_chg'] < 20):
        return False
    
    # 检查震荡幅度（模拟日内震荡）
    # 日线近似判断：上影线小于2%，下影线小于1%，实体涨幅在阈值附近
    upper_shadow = (row['high'] - row['close']) / row['close'] * 100
    lower_shadow = (row['open'] - row['low']) / row['open'] * 100
    if upper_shadow > 2 or lower_shadow > 1:
        return False
    
    # 成交量放大（比前5日均量放大50%以上）
    if idx < 5:
        return False
    avg_vol_5 = stock_data.iloc[idx-5:idx]['vol'].mean()
    if row['vol'] < avg_vol_5 * 1.5:
        return False
    
    return True

# 绩效计算已统一到utils.py的calculate_performance_metrics函数

def main():
    """主回测函数"""
    logger.info("="*80)
    logger.info("可转债套利策略回测程序启动（优化版）")
    logger.info(f"回测时间范围：最近{CONFIG['backtest_days']}个交易日")
    logger.info(f"策略参数：{CONFIG}")
    logger.info("="*80)
    
    # 获取可转债映射
    logger.info("正在获取可转债列表...")
    bond_map = get_convertible_bond_list()
    stock_codes = list(bond_map.keys())
    logger.info(f"获取到{len(stock_codes)}只有对应转债的正股")
    
    # 计算回测日期范围
    end_date = datetime.now().strftime('%Y%m%d')
    start_date = (datetime.now() - timedelta(days=CONFIG['backtest_days']*2)).strftime('%Y%m%d')  # 多取一些数据
    
    # 获取交易日历
    trade_dates = get_trade_dates(start_date, end_date)[:CONFIG['backtest_days']]
    logger.info(f"回测交易日数量：{len(trade_dates)}天")
    
    # 遍历每个交易日回测
    all_trades = []
    
    for date_idx, trade_date in enumerate(trade_dates):
        print(f"\n[{date_idx+1}/{len(trade_dates)}] 回测日期：{trade_date}")
        
        # 获取当日所有正股行情
        daily_data = pro.daily(trade_date=trade_date)
        if daily_data.empty:
            print("当日无行情数据，跳过")
            continue
        
        # 筛选有对应转债的股票
        daily_data = daily_data[daily_data['ts_code'].isin(stock_codes)]
        print(f"当日有对应转债的股票数量：{len(daily_data)}只")
        
        # 检查每只股票是否符合条件
        for _, row in daily_data.iterrows():
            ts_code = row['ts_code']
            
            # 获取该股票的历史数据
            stock_data = get_stock_daily_data(ts_code, 
                                            (datetime.strptime(trade_date, '%Y%m%d') - timedelta(days=30)).strftime('%Y%m%d'),
                                            trade_date)
            if len(stock_data) < 10:
                continue
            
            # 找到当前日期在数据中的索引
            current_idx = stock_data[stock_data['trade_date'] == trade_date].index
            if len(current_idx) == 0:
                continue
            current_idx = current_idx[0]
            
            # 检查是否符合震荡条件
            if not check_shock_condition(stock_data, current_idx):
                continue
            
            # 获取对应转债数据
            bond_info = bond_map[ts_code]
            bond_data = get_bond_daily_data(bond_info['bond_code'],
                                          (datetime.strptime(trade_date, '%Y%m%d') - timedelta(days=10)).strftime('%Y%m%d'),
                                          (datetime.strptime(trade_date, '%Y%m%d') + timedelta(days=10)).strftime('%Y%m%d'))
            if len(bond_data) < 3:
                continue
            
            # 找到转债的当日和次日数据
            bond_current_idx = bond_data[bond_data['trade_date'] == trade_date].index
            if len(bond_current_idx) == 0:
                continue
            bond_current_idx = bond_current_idx[0]
            
            # 模拟交易：当日收盘价买入，次日收盘价卖出
            buy_price = bond_data.iloc[bond_current_idx]['close']
            if bond_current_idx + 1 < len(bond_data):
                sell_price = bond_data.iloc[bond_current_idx + 1]['close']
            else:
                # 如果没有次日数据，用当日最高价作为乐观估计
                sell_price = bond_data.iloc[bond_current_idx]['high']
            
            # 计算收益（扣除佣金和滑点）
            commission = buy_price * COMMON_CONFIG['commission_rate'] + sell_price * COMMON_CONFIG['commission_rate']
            slippage = buy_price * COMMON_CONFIG['slippage_pct'] + sell_price * COMMON_CONFIG['slippage_pct']
            total_cost = commission + slippage
            trade_return = (sell_price - buy_price - total_cost) / buy_price * 100
            
            # 应用止损规则：如果亏损超过2%，止损
            min_price = bond_data.iloc[bond_current_idx]['low']
            max_loss = (min_price - buy_price - total_cost) / buy_price * 100
            if max_loss < -CONFIG['stop_loss_pct']:
                trade_return = -CONFIG['stop_loss_pct']  # 触发止损
            
            all_trades.append({
                'trade_date': trade_date,
                'stock_code': ts_code,
                'stock_name': row['name'],
                'bond_code': bond_info['bond_code'],
                'bond_name': bond_info['bond_name'],
                'buy_price': round(buy_price, 2),
                'sell_price': round(sell_price, 2),
                'return': round(trade_return, 2)
            })
            
            print(f"✅ 触发信号：{row['name']}({ts_code}) 转债：{bond_info['bond_name']} 收益：{trade_return:+.2f}%")
    
    # 计算绩效
    print("\n" + "="*80)
    print("📊 回测结果统计")
    print("="*80)
    
    perf = calculate_strategy_performance(all_trades)
    
    print(f"总交易次数：{perf['total_trades']}次")
    print(f"胜率：{perf['win_rate']:.2f}%")
    print(f"平均单次收益：{perf['avg_return']:.2f}%")
    print(f"平均盈利：{perf['avg_win']:.2f}%")
    print(f"平均亏损：{perf['avg_lose']:.2f}%")
    print(f"盈亏比：{perf['profit_factor']:.2f}")
    print(f"最大回撤：{perf['max_drawdown']:.2f}%")
    print(f"累计总收益：{perf['total_return']:.2f}%")
    
    # 打印交易明细
    if all_trades:
        print("\n📋 交易明细：")
        print(f"{'日期':<10} {'股票名称':<10} {'转债名称':<12} {'收益(%)':<8}")
        print("-"*40)
        for trade in all_trades[:20]:  # 最多显示20条
            print(f"{trade['trade_date']:<10} {trade['stock_name']:<10} {trade['bond_name']:<12} {trade['return']:<8.2f}")
        if len(all_trades) > 20:
            print(f"... 还有{len(all_trades)-20}条记录")
    
    # 保存回测结果
    today = datetime.now().strftime('%Y%m%d')
    save_path = f"/root/.openclaw/workspace/reports/convertible_bond_backtest_{today}.md"
    
    report = f"""# 可转债套利策略回测报告
## 回测参数
- 回测时间：最近{CONFIG['backtest_days']}个交易日
- 10%涨跌幅阈值：{CONFIG['10pct_threshold']}%
- 20%涨跌幅阈值：{CONFIG['20pct_threshold']}%
- 最低震荡时间：{CONFIG['shock_min_minutes']}分钟
- 止损比例：{CONFIG['stop_loss_pct']}%
- 最大转债规模：{CONFIG['max_bond_size']}亿

## 绩效指标
| 指标 | 数值 |
|------|------|
| 总交易次数 | {perf['total_trades']}次 |
| 胜率 | {perf['win_rate']:.2f}% |
| 平均单次收益 | {perf['avg_return']:.2f}% |
| 平均盈利 | {perf['avg_win']:.2f}% |
| 平均亏损 | {perf['avg_lose']:.2f}% |
| 盈亏比 | {perf['profit_factor']:.2f} |
| 最大回撤 | {perf['max_drawdown']:.2f}% |
| 累计总收益 | {perf['total_return']:.2f}% |

## 交易明细
| 日期 | 股票名称 | 转债名称 | 收益(%) |
|------|----------|----------|---------|
"""
    for trade in all_trades:
        report += f"| {trade['trade_date']} | {trade['stock_name']} | {trade['bond_name']} | {trade['return']:.2f} |\n"
    
    with open(save_path, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"\n回测报告已保存到：{save_path}")

if __name__ == "__main__":
    main()
