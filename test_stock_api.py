import requests

def get_all_stock_quotes():
    """获取全市场股票最新行情"""
    try:
        print("开始请求新浪财经API...")
        # 使用新浪财经API获取A股行情
        url = 'http://hq.sinajs.cn/list=sh000001,sz399001'
        headers = {
            'Referer': 'https://finance.sina.com.cn/',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        response = requests.get(url, headers=headers, timeout=30)
        response.encoding = 'gbk'
        
        print(f"状态码: {response.status_code}")
        print(f"响应内容: {response.text}")
        
        if response.status_code != 200:
            print(f"获取行情失败，状态码: {response.status_code}")
            return None
            
        lines = response.text.strip().split('\n')
        stocks = []
        
        for line in lines:
            if not line:
                continue
            parts = line.split('=')
            if len(parts) != 2:
                continue
            code = parts[0].split('_')[-1]
            data = parts[1].strip('"').split(',')
            print(f"代码 {code} 数据长度: {len(data)}")
            if len(data) < 32:
                continue
                
            stock = {
                'code': code,
                'name': data[0],
                'open': float(data[1]),
                'pre_close': float(data[2]),
                'price': float(data[3]),
                'high': float(data[4]),
                'low': float(data[5]),
                'volume': int(data[8]),
                'amount': float(data[9]),
                'date': data[30],
                'time': data[31],
                'timestamp': datetime.now().isoformat()
            }
            stocks.append(stock)
        
        return stocks
    except Exception as e:
        print(f"获取行情异常: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == '__main__':
    from datetime import datetime
    stocks = get_all_stock_quotes()
    if stocks:
        print(f"获取到 {len(stocks)} 只股票数据")
        for s in stocks:
            print(f"{s['code']} {s['name']} 当前价格: {s['price']}")
