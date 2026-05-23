# encoding = utf-8
import logging
import json
import requests
import sys
import datetime

import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

logging.root.setLevel(logging.INFO)
formatter = logging.Formatter('%(levelname)s %(message)s')
handler = logging.StreamHandler(stream=sys.stderr)
handler.setFormatter(formatter)
logging.root.addHandler(handler)


def helper_get_requests_func(method):
    method = method.lower()
    if method == "post":
        return requests.post
    elif method == "get":
        return requests.get


def helper_get_verify_ssl_func(verify_ssl_certificate):
    if verify_ssl_certificate == "0":
        return False
    else:
        return True

def links(original_url, domain):

    # 定义新的基础地址变量（您可以根据需要修改这个值）
    base_url = f"https://{domain}"

    # 找到 /app 开始的位置
    path_start = original_url.find("/app")

    # 如果找到了 /app，就进行替换
    if path_start != -1:
        # 截取 /app 及其之后的所有内容
        url_path = original_url[path_start:]
        
        # 使用 f-string 拼接成新的 URL
        results_link = f"{base_url}{url_path}"
        
        return results_link

def text(data_json):
    lines = []

    for key, value in data_json.items():
        val_str = str(value)
        if len(val_str.encode('utf-8')) >= 20:
            # 如果字符串长度超过20个字节，截取前200个字符并添加省略号
            val_str = val_str[:200] + "省略..."

        line = f"{key}: {val_str}"
        lines.append(line)
    result_text = "    " + "\n    ".join(lines)

    return result_text


def main(data):
    # 读取配置信息
    config = data.get('configuration', {})  # 从输入数据中获取配置
    url = config.get("url")
    domain = config.get("domain", "example.com")
    method_name = config.get("method", "post")
    verify_ssl = helper_get_verify_ssl_func(config.get("verify_ssl_certificate", "1"))
    timeout = int(config.get("timeout", 30))


    # 获取当前日期，格式为 2026/03/09 15:04:05
    current_date = datetime.datetime.now().strftime("%Y/%m/%d %H:%M:%S")

    # 提取搜索结果链接

    results_link = links(data.get('results_link'), domain)

    # 提取告警名称和触发的数据内容
    search_name = data.get('search_name', '未知告警')
    result_data = data.get('result', {})

    # 构造告警内容，使用 f-string 自动获取日期并拼接数据
    results_text = text(result_data)

    alert_text = f"🕞时间：[{current_date}]\n⚔️告警规则：{search_name}\n⬇首行告警结果⬇\n{results_text} \n⬆首行告警结果⬆\n🔗搜索结果Link：{results_link}"
    
    headers = {"Content-Type": "application/json"}
    payload = {
        "title": f"📌SIEM平台告警: {search_name}",
        "text": alert_text
    }


    # 选择请求方法
    req_func = helper_get_requests_func(method_name)
    
    # 执行发送
    try:
        sid = data.get('sid')
        logging.info(f"正在发送告警，Job ID: {sid}")
        res = req_func(
            url, 
            headers=headers, 
            json=payload, 
            timeout=timeout, 
            verify=verify_ssl
        )
        logging.info(f"发送成功，状态码: {res.status_code}")
    except Exception as e:
        logging.error(f"请求失败: {e}")

if len(sys.argv) > 1 and sys.argv[1] == "--execute":
    data = json.load(sys.stdin)
    main(data)