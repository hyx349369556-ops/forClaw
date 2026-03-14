#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
回测脚本统一配置文件
"""

import os

# 简化配置，直接读取环境变量或手动设置
# 请在这里填写你的Tushare Token，或者设置系统环境变量TUSHARE_TOKEN
TUSHARE_TOKEN = os.getenv('TUSHARE_TOKEN', '')

# 如果不需要环境变量，直接在这里填Token：
# TUSHARE_TOKEN = 'your_token_here'

# 策略通用配置
COMMON_CONFIG = {
    "stop_loss_pct": 2.0,           # 止损比例
    "commission_rate": 0.0001,      # 佣金率（万1）
    "slippage_pct": 0.001,          # 滑点（千1）
    "cache_dir": "./cache",         # 数据缓存目录
    "result_dir": "./results",      # 结果保存目录
}

# 可转债策略配置
CONVERTIBLE_BOND_CONFIG = {
    "10pct_threshold": 8.0,         # 10%涨跌幅股票的触发阈值
    "20pct_threshold": 17.5,        # 20%涨跌幅股票的触发阈值
    "shock_min_minutes": 10,        # 最低震荡时间要求（分钟）
    "shock_max_minutes": 20,        # 最大震荡时间（分钟）
    "max_bond_size": 8.0,           # 可转债最大规模（亿）
    "backtest_days": 60,            # 回测天数
}

# 60天回测配置
BACKTEST_60DAY_CONFIG = {
    "lookback_days": 60,            # 回测天数
    "min_liquidity": 1000000,       # 最低流动性要求（成交额/日）
    "max_position": 0.1,            # 单票最大仓位
}

# 创建必要目录
os.makedirs(COMMON_CONFIG['cache_dir'], exist_ok=True)
os.makedirs(COMMON_CONFIG['result_dir'], exist_ok=True)
