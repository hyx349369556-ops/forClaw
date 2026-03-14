#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
回测工具函数库
"""

import os
import json
import pickle
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import tushare as ts
from config import TUSHARE_TOKEN, COMMON_CONFIG

# 初始化Tushare
pro = ts.pro_api(TUSHARE_TOKEN) if TUSHARE_TOKEN else None

# 缓存目录
CACHE_DIR = COMMON_CONFIG['cache_dir']

def get_cache_path(key: str) -> str:
    """获取缓存文件路径"""
    return os.path.join(CACHE_DIR, f"{key}.pkl")

def load_cache(key: str, expire_hours: int = 24) -> Optional[Any]:
    """加载缓存"""
    cache_path = get_cache_path(key)
    if not os.path.exists(cache_path):
        return None
    
    # 检查缓存是否过期
    mtime = os.path.getmtime(cache_path)
    if (datetime.now().timestamp() - mtime) > expire_hours * 3600:
        return None
    
    try:
        with open(cache_path, 'rb') as f:
            return pickle.load(f)
    except:
        return None

def save_cache(key: str, data: Any) -> None:
    """保存缓存"""
    cache_path = get_cache_path(key)
    try:
        with open(cache_path, 'wb') as f:
            pickle.dump(data, f)
    except Exception as e:
        print(f"缓存保存失败: {e}")

def get_trade_dates(start_date: str, end_date: str) -> List[str]:
    """获取交易日历，带缓存"""
    cache_key = f"trade_dates_{start_date}_{end_date}"
    cached = load_cache(cache_key, expire_hours=720)  # 缓存30天
    if cached is not None:
        return cached
    
    trade_cal = pro.trade_cal(exchange='', start_date=start_date, end_date=end_date, is_open='1')
    trade_dates = trade_cal['cal_date'].sort_values(ascending=False).tolist()
    
    save_cache(cache_key, trade_dates)
    return trade_dates

def get_stock_daily_batch(ts_codes: List[str], start_date: str, end_date: str) -> pd.DataFrame:
    """批量获取股票日线数据，带缓存"""
    cache_key = f"stock_daily_batch_{'_'.join(ts_codes[:10])}_{start_date}_{end_date}_{len(ts_codes)}"
    cached = load_cache(cache_key, expire_hours=24)
    if cached is not None:
        return cached
    
    all_data = []
    for ts_code in ts_codes:
        try:
            df = pro.daily(ts_code=ts_code, start_date=start_date, end_date=end_date)
            if not df.empty:
                all_data.append(df)
        except Exception as e:
            print(f"获取{ts_code}数据失败: {e}")
            continue
    
    result = pd.concat(all_data, ignore_index=True) if all_data else pd.DataFrame()
    save_cache(cache_key, result)
    return result

def get_convertible_bond_list() -> Dict:
    """获取可转债列表，带缓存"""
    cache_key = "convertible_bond_list"
    cached = load_cache(cache_key, expire_hours=24)
    if cached is not None:
        return cached
    
    df = pro.cb_basic()
    bond_map = {}
    for _, row in df.iterrows():
        if row['list_date'] and row['delist_date'] is None:
            if row.get('remain_size', 999) > COMMON_CONFIG.get('max_bond_size', 8) * 10000:
                continue
            bond_map[row['stk_code']] = {
                'bond_code': row['ts_code'],
                'bond_name': row['bond_short_name'],
                'remain_size': row.get('remain_size', 0) / 10000
            }
    
    save_cache(cache_key, bond_map)
    return bond_map

def calculate_performance_metrics(returns: List[float], risk_free_rate: float = 0.03) -> Dict:
    """计算完整的绩效指标"""
    if not returns:
        return {
            "total_trades": 0,
            "win_rate": 0,
            "avg_return": 0,
            "total_return": 0,
            "max_drawdown": 0,
            "sharpe_ratio": 0,
            "sortino_ratio": 0,
            "calmar_ratio": 0,
            "profit_factor": 0,
            "win_loss_ratio": 0
        }
    
    returns_arr = np.array(returns)
    win_trades = returns_arr[returns_arr > 0]
    lose_trades = returns_arr[returns_arr <= 0]
    
    # 累计收益
    cumulative = np.cumprod(1 + returns_arr / 100)
    total_return = (cumulative[-1] - 1) * 100
    
    # 最大回撤
    peak = np.maximum.accumulate(cumulative)
    drawdown = (peak - cumulative) / peak * 100
    max_drawdown = np.max(drawdown) if len(drawdown) > 0 else 0
    
    # 收益率
    avg_return = np.mean(returns_arr)
    win_rate = len(win_trades) / len(returns_arr) * 100 if len(returns_arr) > 0 else 0
    
    # 风险调整指标
    annualized_return = (1 + total_return / 100) ** (252 / len(returns_arr)) - 1
    annualized_volatility = np.std(returns_arr / 100) * np.sqrt(252)
    
    # 夏普比率
    excess_return = annualized_return - risk_free_rate
    sharpe_ratio = excess_return / annualized_volatility if annualized_volatility > 0 else 0
    
    # 索提诺比率（只考虑下行波动率）
    downside_returns = returns_arr[returns_arr < 0] / 100
    downside_volatility = np.std(downside_returns) * np.sqrt(252) if len(downside_returns) > 0 else 0
    sortino_ratio = excess_return / downside_volatility if downside_volatility > 0 else 0
    
    # 卡玛比率
    calmar_ratio = annualized_return / (max_drawdown / 100) if max_drawdown > 0 else float('inf')
    
    # 盈亏比
    avg_win = np.mean(win_trades) if len(win_trades) > 0 else 0
    avg_lose = np.mean(np.abs(lose_trades)) if len(lose_trades) > 0 else 0
    win_loss_ratio = avg_win / avg_lose if avg_lose > 0 else float('inf')
    
    # 利润因子
    profit_factor = np.sum(win_trades) / np.sum(np.abs(lose_trades)) if len(lose_trades) > 0 and np.sum(np.abs(lose_trades)) > 0 else float('inf')
    
    return {
        "total_trades": len(returns_arr),
        "win_rate": round(win_rate, 2),
        "avg_return": round(avg_return, 2),
        "avg_win": round(avg_win, 2),
        "avg_lose": round(avg_lose, 2),
        "total_return": round(total_return, 2),
        "max_drawdown": round(max_drawdown, 2),
        "sharpe_ratio": round(sharpe_ratio, 2),
        "sortino_ratio": round(sortino_ratio, 2),
        "calmar_ratio": round(calmar_ratio, 2),
        "profit_factor": round(profit_factor, 2),
        "win_loss_ratio": round(win_loss_ratio, 2),
        "annualized_return": round(annualized_return * 100, 2),
        "annualized_volatility": round(annualized_volatility * 100, 2)
    }

def save_backtest_result(result: Dict, strategy_name: str, params: Dict = None) -> str:
    """保存回测结果"""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    param_str = "_" + "_".join([f"{k}={v}" for k, v in params.items()]) if params else ""
    filename = f"{strategy_name}_{timestamp}{param_str}.json"
    save_path = os.path.join(COMMON_CONFIG['result_dir'], filename)
    
    with open(save_path, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    
    print(f"回测结果已保存到: {save_path}")
    return save_path

def export_to_excel(data: pd.DataFrame, filename: str, sheet_name: str = "Sheet1") -> str:
    """导出到Excel，解决中文乱码问题"""
    if not filename.endswith('.xlsx'):
        filename += '.xlsx'
    
    save_path = os.path.join(COMMON_CONFIG['result_dir'], filename)
    
    # 使用openpyxl引擎，支持中文
    with pd.ExcelWriter(save_path, engine='openpyxl') as writer:
        data.to_excel(writer, sheet_name=sheet_name, index=False)
    
    print(f"Excel文件已导出到: {save_path}")
    return save_path
