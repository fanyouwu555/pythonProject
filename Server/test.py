import requests
import json
import os


def fetch_and_download_source_file():
    # 1. 配置请求参数（从curl命令中提取）
    url = "https://admin.hmcst.com/api/hmcst/dapTransformTaskLog/page"

    # 请求头（保持与curl一致，注意去掉无效的分号）
    headers = {
        'accept': 'application/json, text/plain, */*',
        'accept-language': 'zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6',
        'applicationid': '564375087995460743',
        'authorization': 'bGFtcF93ZWJfcHJvX3NveWJlYW46bGFtcF93ZWJfcHJvX3NveWJlYW5fc2VjcmV0',
        'content-type': 'application/json;charset=UTF-8',
        'dnt': '1',
        'gray_version': '',  # 空值保留
        'origin': 'https://admin.hmcst.com',
        'priority': 'u=1, i',
        'referer': 'https://admin.hmcst.com/',
        'sec-ch-ua': '"Chromium";v="142", "Microsoft Edge";v="142", "Not_A Brand";v="99"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Windows"',
        'sec-fetch-dest': 'empty',
        'sec-fetch-mode': 'cors',
        'sec-fetch-site': 'same-origin',
        'tenantid': '1',
        'token': 'vb_PsGfEidgEtI2Gn_AmfcsvfaQhqJmIch__',
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36 Edg/142.0.0.0'
    }

    # Cookie（从curl的 -b 参数提取）
    cookies = {
        'Token': 'vb_PsGfEidgEtI2Gn_AmfcsvfaQhqJmIch__'
    }

    # 请求体（JSON格式）
    data = {
        "model": {},
        "current": 1,
        "size": 20
    }

    try:
        # 2. 发送POST请求
        print("正在请求接口...")
        response = requests.post(
            url=url,
            headers=headers,
            cookies=cookies,
            json=data,  # 自动序列化JSON并设置Content-Type（与headers一致）
            timeout=30  # 超时时间30秒
        )

        # 检查请求是否成功
        response.raise_for_status()  # 若状态码非200，抛出HTTPError
        print(f"接口请求成功，状态码：{response.status_code}")

        # 3. 解析响应数据
        response_json = response.json()
        print("响应数据结构：", json.dumps(response_json, ensure_ascii=False, indent=2))

        # 提取目标文件URL（按层级解析）
        records = response_json.get("data", {}).get("records", [])
        if not records:
            raise ValueError("响应中 data.records 为空，无数据可提取")

        first_record = records[0]
        source_file_url = first_record.get("echoMap", {}).get("sourceFile")
        if not source_file_url:
            raise KeyError("目标字段 data.records[0].echoMap.sourceFile 不存在或为空")

        print(f"提取到源文件URL：{source_file_url}")

        # 4. 下载文件到本地
        print("正在下载文件...")
        # 从URL中提取文件名（如果URL包含文件名）
        file_name = source_file_url.split("/")[-1] if "/" in source_file_url else "source_file"
        # 本地保存路径（当前目录）
        save_path = os.path.join(os.getcwd(), file_name)

        # 下载文件（携带原请求的认证信息，确保有权限访问）
        download_response = requests.get(
            url=source_file_url,
            headers={'user-agent': headers['user-agent']},  # 复用UA
            cookies=cookies,  # 携带认证Cookie
            stream=True,  # 流式下载（适合大文件）
            timeout=60
        )
        download_response.raise_for_status()

        # 写入文件
        with open(save_path, 'wb') as file:
            for chunk in download_response.iter_content(chunk_size=8192):
                if chunk:
                    file.write(chunk)

        print(f"文件下载成功！保存路径：{save_path}")

    except requests.exceptions.RequestException as e:
        print(f"网络请求失败：{str(e)}")
    except (json.JSONDecodeError, KeyError, ValueError) as e:
        print(f"数据解析失败：{str(e)}")
    except Exception as e:
        print(f"未知错误：{str(e)}")


if __name__ == "__main__":
    fetch_and_download_source_file()