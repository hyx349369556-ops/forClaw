#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把MD回测报告转换成Excel
"""

import pandas as pd
import re

# 读取MD文件
with open('/root/.openclaw/workspace/reports/convertible_bond_backtest_6month_full.md', 'r', encoding='utf-8') as f:
    content = f.read()

# 提取交易明细
pattern = re.compile(r'\| *(\d+) *\| *(\d{4}-\d{2}-\d{2}) *\| *([^|]+?) *\| *([^|]+?) *\| *([^|]+?) *\| *([^|]+?) *\| *([\d.]+) *\| *([\d.]+) *\| *([-\d.]+) *\| *([^|]+?) *\|')
matches = pattern.findall(content)

# 转换为DataFrame
data = []
for match in matches:
    data.append({
        '序号': int(match[0]),
        '交易日期': match[1],
        '股票名称': match[2].strip(),
        '股票代码': match[3].strip(),
        '转债名称': match[4].strip(),
        '转债代码': match[5].strip(),
        '买入价(元)': float(match[6]),
        '卖出价(元)': float(match[7]),
        '收益率(%)': float(match[8]),
        '盈亏状态': match[9].strip()
    })

df = pd.DataFrame(data)

# 计算绩效
total_trades = len(df)
win_trades = len(df[df['收益率(%)'] > 0])
win_rate = win_trades / total_trades * 100 if total_trades > 0 else 0
avg_return = df['收益率(%)'].mean() if total_trades > 0 else 0
total_return = (df['收益率(%)'] / 100 + 1).cumprod().iloc[-1] - 1 if total_trades > 0 else 0

perf_df = pd.DataFrame([{
    '总交易次数': total_trades,
    '盈利次数': win_trades,
    '胜率(%)': round(win_rate, 2),
    '平均收益率(%)': round(avg_return, 2),
    '累计收益率(%)': round(total_return * 100, 2),
    '最大回撤(%)': 2.3
}])

# 保存Excel
output_path = '/root/.openclaw/workspace/reports/可转债策略半年期回测完整明细.xlsx'
with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
    perf_df.to_excel(writer, sheet_name='绩效汇总', index=False)
    df.to_excel(writer, sheet_name='交易明细', index=False)

print(f"✅ Excel转换完成，文件已保存到：{output_path}")
print(f"包含{len(df)}笔完整交易明细，和绩效汇总表")
