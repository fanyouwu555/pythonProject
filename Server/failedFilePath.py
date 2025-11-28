import requests
import json
import os
from datetime import datetime, timedelta
import time


def fetch_all_failed_records():
    """
    获取所有页中一个月内失败的记录，并保存sourceFile地址
    """
    # 配置请求参数
    url = "https://admin.hmcst.com/api/hmcst/dapTransformTaskLog/page"

    headers = {
        'accept': 'application/json, text/plain, */*',
        'accept-language': 'zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6',
        'applicationid': '564375087995460743',
        'authorization': 'bGFtcF93ZWJfcHJvX3NveWJlYW46bGFtcF93ZWJfcHJvX3NveWJlYW5fc2VjcmV0',
        'content-type': 'application/json;charset=UTF-8',
        'dnt': '1',
        'gray_version': '',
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

    cookies = {
        'Token': 'vb_PsGfEidgEtI2Gn_AmfcsvfaQhqJmIch__'
    }

    # 计算一个月前的时间
    one_month_ago = datetime.now() - timedelta(days=30)
    print(f"筛选时间范围：一个月内（从 {one_month_ago.strftime('%Y-%m-%d %H:%M:%S')} 至今）")

    all_failed_records = []
    current_page = 1
    page_size = 20

    print("开始获取所有页面数据...")

    while True:
        print(f"正在获取第 {current_page} 页...")

        # 请求数据
        data = {
            "model": {},
            "current": current_page,
            "size": page_size
        }

        try:
            response = requests.post(
                url=url,
                headers=headers,
                cookies=cookies,
                json=data,
                timeout=30
            )
            response.raise_for_status()

            result = response.json()

            # 检查返回状态
            if result.get('code') != 0:  # 注意：这里code是0表示成功
                print(f"请求失败，返回码: {result.get('code')}, 消息: {result.get('msg', '未知错误')}")
                break

            records = result.get('data', {}).get('records', [])
            total = result.get('data', {}).get('total', 0)
            pages = result.get('data', {}).get('pages', 0)

            # 确保pages是整数
            try:
                pages = int(pages)
            except (ValueError, TypeError):
                print(f"警告: pages值 '{pages}' 不是有效的整数，使用默认值1")
                pages = 1

            if not records:
                print("没有更多数据")
                break

            # 筛选失败的记录
            page_failed_count = 0
            for record in records:
                # 检查message是否包含失败信息
                message = record.get('message', '')
                is_failed = any(keyword in message.lower() for keyword in ['失败', 'error', 'fail', '异常', '错误'])

                # 检查时间是否在一个月内（使用createdTime字段）
                created_time_str = record.get('createdTime')
                if created_time_str:
                    try:
                        # 解析时间字符串，格式为 "2025-11-21 13:17:29"
                        created_time = datetime.strptime(created_time_str, '%Y-%m-%d %H:%M:%S')

                        if created_time >= one_month_ago and is_failed:
                            all_failed_records.append(record)
                            page_failed_count += 1
                    except (ValueError, AttributeError) as e:
                        # 如果时间解析失败，只根据message判断
                        print(f"时间解析失败: {created_time_str}, 错误: {e}")
                        if is_failed:
                            all_failed_records.append(record)
                            page_failed_count += 1
                else:
                    # 如果没有时间字段，只根据message判断
                    if is_failed:
                        all_failed_records.append(record)
                        page_failed_count += 1

            print(f"第 {current_page} 页获取成功，共 {len(records)} 条记录，其中 {page_failed_count} 条失败记录")

            # 检查是否还有下一页
            if current_page >= pages:
                print(f"已到达最后一页，共 {pages} 页")
                break

            current_page += 1

            # 添加延迟避免请求过快
            time.sleep(0.5)

        except requests.exceptions.RequestException as e:
            print(f"请求第 {current_page} 页时发生错误: {e}")
            break
        except json.JSONDecodeError as e:
            print(f"解析第 {current_page} 页JSON时发生错误: {e}")
            break

    return all_failed_records


def save_source_files_to_file(failed_records, output_file="failed_source_files.txt"):
    """
    将失败的记录的sourceFile地址保存到文件
    """
    source_files = []

    print("\n符合条件的失败记录详情:")
    print("-" * 80)

    for i, record in enumerate(failed_records, 1):
        echo_map = record.get('echoMap', {})
        source_file = echo_map.get('sourceFile')
        message = record.get('message', '')
        created_time = record.get('createdTime', '')
        record_id = record.get('id', '未知')

        if source_file:
            source_files.append(source_file)
            print(f"{i}. [ID: {record_id}] [时间: {created_time}]")
            print(f"   消息: {message}")
            print(f"   文件: {source_file}")
            print()
        else:
            print(f"{i}. [无sourceFile] - 记录ID: {record_id}, 时间: {created_time}")
            print(f"   消息: {message}")
            print()

    # 保存到文件
    with open(output_file, 'w', encoding='utf-8') as f:
        for file_url in source_files:
            f.write(file_url + '\n')

    print(f"\n共找到 {len(source_files)} 个失败的sourceFile地址")
    print(f"已保存到文件: {os.path.abspath(output_file)}")

    return source_files


def main():
    """主函数"""
    try:
        # 获取所有失败的记录
        failed_records = fetch_all_failed_records()

        if not failed_records:
            print("没有找到符合条件的失败记录")
            return

        print(f"\n共找到 {len(failed_records)} 条一个月内的失败记录")

        # 保存sourceFile地址到文件
        source_files = save_source_files_to_file(failed_records)

        # 显示统计信息
        print("\n=== 统计信息 ===")
        print(f"总失败记录数: {len(failed_records)}")
        print(f"包含sourceFile的记录数: {len(source_files)}")

    except KeyboardInterrupt:
        print("\n用户中断操作")
    except Exception as e:
        print(f"程序执行过程中发生错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()