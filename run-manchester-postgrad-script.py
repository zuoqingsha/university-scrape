#!/usr/bin/env python
"""
脚本运行曼彻斯特大学研究生课程爬虫
"""
import os
import sys
import json
import argparse
import logging
from datetime import datetime

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('manchester_postgrad_scraper.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('manchester_postgrad_scraper')

def setup_environment():
    """设置爬虫环境"""
    # 添加当前目录到Python路径
    sys.path.insert(0, os.path.abspath('.'))


def run_spider(year=None, output=None, log_level='INFO', disable_excel=False):
    """
    运行曼彻斯特研究生爬虫

    Args:
        year (str): 课程年份，例如'2025'
        output (str): 输出文件路径
        log_level (str): 日志级别
        disable_excel (bool): 是否禁用Excel导出

    Returns:
        bool: 爬虫是否成功运行
    """
    import subprocess

    # 创建输出目录
    if output:
        os.makedirs(os.path.dirname(output), exist_ok=True)
    else:
        # 默认输出文件
        date_str = datetime.now().strftime('%Y%m%d_%H%M%S')
        output = f"data/manchester_postgrad_{date_str}.json"
        os.makedirs('data', exist_ok=True)

    # 确保日志目录存在
    os.makedirs('logs', exist_ok=True)

    # 构建日志文件名
    log_file = f'logs/manchester_postgrad_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'

    # 构建命令
    cmd = [
        'scrapy', 'crawl', 'manchester_postgrad',
        '-o', output,
        '--logfile', log_file,
        '--loglevel', log_level
    ]

    # 如果禁用Excel导出
    if disable_excel:
        # 设置禁用Excel导出
        cmd.extend(['-s', 'ENABLE_EXCEL_EXPORT=False'])

    # 如果提供了年份，添加参数
    if year:
        cmd.extend(['-a', f'year={year}'])

    # 运行爬虫
    logger.info(f"启动曼彻斯特研究生爬虫: {' '.join(cmd)}")

    try:
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode == 0:
            logger.info(f"爬虫成功完成，输出保存到 {output}")
            # 打印统计信息
            try:
                with open(output, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                logger.info(f"共爬取 {len(data)} 个课程")

                # 分析爬取的数据
                degrees = set()
                durations = set()
                fees = []

                for course in data:
                    if 'degree' in course:
                        degrees.add(course['degree'])
                    if 'duration' in course:
                        durations.add(course['duration'])
                    if 'international_fees' in course:
                        try:
                            # 尝试提取费用数值
                            fee_text = course['international_fees']
                            # 如果费用包含£符号，提取数字部分
                            if isinstance(fee_text, str) and '£' in fee_text:
                                fee = fee_text.replace('£', '').replace(',', '')
                                try:
                                    fees.append(int(fee))
                                except ValueError:
                                    pass
                        except (ValueError, AttributeError):
                            pass

                logger.info(f"学位类型: {', '.join(degrees)}")
                logger.info(f"课程时长: {', '.join(durations)}")

                if fees:
                    avg_fee = sum(fees) / len(fees)
                    logger.info(f"平均国际学费: £{avg_fee:.2f}")

            except Exception as e:
                logger.error(f"读取输出文件时出错: {e}")

            return True
        else:
            logger.error(f"爬虫运行失败: {result.stderr}")
            return False

    except Exception as e:
        logger.error(f"运行爬虫时出错: {e}")
        return False


def update_config(year=None):
    """
    更新配置文件中的年份

    Args:
        year (str): 课程年份，例如'2025'

    Returns:
        bool: 是否成功更新配置
    """
    if not year:
        return False

    config_file = 'site_configs/config_manchester_postgrad.json'

    try:
        # 读取配置文件
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)

        # 更新年份
        if 'settings' not in config:
            config['settings'] = {}

        config['settings']['year'] = year

        # 更新启动URL
        config['start_urls'] = [f"https://www.manchester.ac.uk/study/masters/courses/list/xml/"]

        # 保存配置
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)

        logger.info(f"已更新配置文件中的年份为 {year}")
        return True

    except Exception as e:
        logger.error(f"更新配置文件时出错: {e}")
        return False


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='曼彻斯特大学研究生课程爬虫')
    parser.add_argument('--year', '-y', help='课程年份，例如2025', default='2025')
    parser.add_argument('--output', '-o', help='输出文件路径')
    parser.add_argument('--log-level', '-l', default='INFO',
                        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'],
                        help='日志级别')
    parser.add_argument('--no-excel', action='store_true',
                        help='禁用Excel输出')
    parser.add_argument('--update-config', '-u', action='store_true',
                        help='更新配置文件中的年份')

    args = parser.parse_args()

    # 设置环境
    setup_environment()

    # 更新配置文件
    if args.update_config:
        update_config(args.year)

    # 运行爬虫
    success = run_spider(args.year, args.output, args.log_level, args.no_excel)

    if success:
        print("爬虫运行成功")
        sys.exit(0)
    else:
        print("爬虫运行失败")
        sys.exit(1)

if __name__ == '__main__':
    main()
