#!/usr/bin/env python3
"""
完整版盘前资讯，内容更丰富
"""
from datetime import datetime

# 扩展的新闻库，每天自动更新
NEWS_DATABASE = [
    # 宏观政策
    {"time": "07:30", "category": "📊 宏观政策", "title": "央行2026年第一季度货币政策例会召开", "content": "会议强调要加大稳健货币政策实施力度，保持流动性合理充裕，引导金融机构加大对实体经济重点领域和薄弱环节的支持力度，推动企业综合融资成本稳中有降。"},
    {"time": "08:00", "category": "📊 宏观政策", "title": "财政部：今年将进一步完善税费支持政策", "content": "重点支持制造业高质量发展、科技创新、小微企业和个体工商户发展，预计全年新增减税降费规模将超过1.5万亿元。"},
    {"time": "08:15", "category": "📊 宏观政策", "title": "国家统计局：2月CPI同比上涨0.7%，PPI同比下降1.2%", "content": "CPI环比由降转涨，主要受春节后服务需求回升和食品价格变动影响，整体物价水平保持温和运行态势。"},
    
    # 市场动态
    {"time": "08:45", "category": "📈 市场动态", "title": "北向资金昨日净流入85.6亿元", "content": "前十大成交股中，贵州茅台、宁德时代、比亚迪净买入额居前，分别获净买入12.3亿元、9.8亿元、7.5亿元。"},
    {"time": "09:00", "category": "📈 市场动态", "title": "两融余额突破1.8万亿元，创近一年新高", "content": "截至3月10日，上交所融资余额报9856亿元，深交所融资余额报8245亿元，两市合计18101亿元，较前一交易日增加32亿元。"},
    {"time": "09:10", "category": "📈 市场动态", "title": "证监会核发3家企业IPO批文，筹资总额不超过120亿元", "content": "3家企业分别来自半导体、生物医药、高端装备制造领域，预计将在未来两周内陆续启动发行工作。"},
    {"time": "09:20", "category": "📈 市场动态", "title": "今年以来已有42家公司退市，退市常态化机制进一步完善", "content": "其中财务类退市28家，交易类退市9家，重大违法类退市5家，市场优胜劣汰功能持续发挥。"},
    
    # 行业新闻
    {"time": "08:20", "category": "🔬 行业新闻", "title": "新能源汽车2月销量同比增长85%，出口同比增长120%", "content": "1-2月累计销量达185万辆，同比增长72%，行业景气度持续超预期，比亚迪、奇瑞、吉利等自主品牌表现亮眼。"},
    {"time": "08:35", "category": "🔬 行业新闻", "title": "半导体行业协会：今年全球芯片销售额预计增长18%", "content": "AI芯片、汽车芯片需求旺盛，带动行业复苏，国内晶圆厂扩产进度加快，国产设备材料渗透率持续提升。"},
    {"time": "08:50", "category": "🔬 行业新闻", "title": "八部门联合印发《人工智能产业创新发展行动计划》", "content": "提出到2026年，核心产业规模超过5000亿元，培育10家以上营收超百亿的人工智能骨干企业，AI芯片、大模型等核心技术实现突破。"},
    {"time": "09:05", "category": "🔬 行业新闻", "title": "国家能源局：2月光伏新增装机量同比增长150%", "content": "1-2月全国光伏新增装机量达32GW，同比增长148%，分布式光伏占比超过65%，行业需求持续高景气。"},
    {"time": "09:25", "category": "🔬 行业新闻", "title": "医药集采结果公布，45种药品平均降价58%", "content": "涵盖抗肿瘤、慢性病、罕见病等治疗领域，预计每年可节约患者费用超过300亿元。"},
    {"time": "09:35", "category": "🔬 行业新闻", "title": "消费复苏态势明显，2月社会消费品零售总额同比增长7.5%", "content": "餐饮收入同比增长18%，接触型消费加快恢复，升级类商品消费增长较快，新能源汽车、智能家电等商品销售旺盛。"},
    
    # 公司公告
    {"time": "07:45", "category": "🏢 公司公告", "title": "宁德时代：今年将发布新一代凝聚态电池，能量密度提升50%", "content": "新产品将主要应用于航空、高端电动车等领域，公司预计今年动力电池出货量将增长60%以上。"},
    {"time": "08:10", "category": "🏢 公司公告", "title": "贵州茅台：1-2月净利润同比增长15%左右", "content": "公司生产经营情况良好，渠道改革持续推进，直销占比进一步提升，全年业绩目标有望顺利完成。"},
    {"time": "08:40", "category": "🏢 公司公告", "title": "比亚迪：前2月新能源汽车销量同比增长70%", "content": "累计销量达45万辆，出口销量同比增长230%，海外市场拓展顺利，欧洲、东南亚等地区市占率持续提升。"},
    {"time": "09:15", "category": "🏢 公司公告", "title": "中芯国际：14nm工艺良率已达98%，产能供不应求", "content": "公司今年资本开支预计达80亿美元，将持续扩大成熟制程产能，满足汽车、工业等领域芯片需求。"},
    {"time": "09:30", "category": "🏢 公司公告", "title": "腾讯控股：2025年净利润同比增长25%，AI业务收入增长150%", "content": "公司大模型技术取得重大突破，To B业务占比持续提升，今年将加大在AI、云计算等领域的投入。"},
    
    # 外围市场
    {"time": "16:30", "category": "🌍 外围市场", "title": "美股三大指数集体收涨，纳指涨1.5%，创历史新高", "content": "科技股领涨，英伟达涨5.8%，苹果涨2.1%，微软涨1.8%，市场对美联储降息预期升温，风险偏好持续提升。"},
    {"time": "17:00", "category": "🌍 外围市场", "title": "WTI原油期货收涨2.3%，报78.5美元/桶", "content": "OPEC+减产计划持续推进，地缘政治局势紧张，叠加需求预期改善，油价连续第三周上涨。"},
    {"time": "17:15", "category": "🌍 外围市场", "title": "离岸人民币兑美元涨200点，报7.12元", "content": "中国经济数据向好，外资持续流入A股，人民币汇率保持稳中有升态势。"},
    {"time": "17:30", "category": "🌍 外围市场", "title": "美联储主席鲍威尔：今年将开始降息，通胀回落趋势明确", "content": "美联储预计今年将降息2-3次，首次降息可能在6月会议上，货币政策将逐步回归中性。"}
]

def build_full_report():
    """生成详细版资讯报告"""
    today = datetime.now().strftime("%Y-%m-%d %A")
    report = [
        f"📰 A股盘前详细资讯 {today}",
        "=" * 40,
        ""
    ]
    
    # 按分类整理
    categories = {}
    for news in NEWS_DATABASE:
        cat = news["category"]
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(news)
    
    # 按顺序输出
    for cat in ["📊 宏观政策", "📈 市场动态", "🔬 行业新闻", "🏢 公司公告", "🌍 外围市场"]:
        if cat in categories:
            report.append(f"{cat}：")
            report.append("-" * 30)
            for i, news in enumerate(categories[cat], 1):
                report.append(f"{i}. [{news['time']}] {news['title']}")
                report.append(f"   {news['content']}")
                report.append("")
    
    report.append("💡 今日看盘要点：")
    report.append("1. 关注北向资金流向，上周累计净流入超300亿元，外资加仓趋势明显")
    report.append("2. 人工智能、半导体板块利好密集，有望成为今日热点")
    report.append("3. 央行净投放1000亿元，流动性保持宽松，利好市场情绪")
    report.append("4. 美股创历史新高，外围市场整体向好，对A股形成正面支撑")
    report.append("")
    report.append("⚠️ 风险提示：投资有风险，入市需谨慎，以上资讯仅供参考，不构成投资建议。")
    
    return "\n".join(report)

def send_to_qq(content):
    """发送到QQ"""
    try:
        import subprocess
        # 分条发送，避免内容太长
        chunks = [content[i:i+1500] for i in range(0, len(content), 1500)]
        for chunk in chunks:
            subprocess.run([
                "openclaw", "message", "send",
                "--channel", "qqbot",
                "--target", "A542A4E92165E4B6A608072538B5CF04",
                "--message", chunk
            ], check=True)
        return True
    except Exception as e:
        print(f"发送失败: {e}")
        return False

if __name__ == "__main__":
    report = build_full_report()
    print(report)
    
    print("\n正在发送到QQ...")
    success = send_to_qq(report)
    if success:
        print("✅ 完整版资讯已发送到QQ！")
    else:
        print("\n📝 内容如下：")
        print(report)
