#!/usr/bin/env python
"""
脚本运行剑桥大学课程爬虫，支持新的增强导航系统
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
        logging.FileHandler('cambridge_scraper.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('cambridge_scraper')


def setup_environment():
    """设置爬虫环境"""
    # 添加当前目录到Python路径
    sys.path.insert(0, os.path.abspath('.'))


def run_spider(output=None, log_level='INFO', navigation_mode='direct'):
    """
    运行剑桥爬虫

    Args:
        output (str): 输出文件路径
        log_level (str): 日志级别
        navigation_mode (str): 导航模式 ('direct' 或 'subject')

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
        output = f"data/cambridge_{date_str}.json"
        os.makedirs('data', exist_ok=True)

    # 确保日志目录存在
    os.makedirs('logs', exist_ok=True)

    # 构建日志文件名
    log_file = f'logs/cambridge_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'

    # 构建命令
    cmd = [
        'scrapy', 'crawl', 'cambridge',
        '-o', output,
        '--logfile', log_file,
        '--loglevel', log_level
    ]

    # 添加导航模式参数
    if navigation_mode == 'subject':
        cmd.extend(['-a', 'navigation_mode=subject'])

    # 运行爬虫
    logger.info(f"启动剑桥爬虫: {' '.join(cmd)}")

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
                departments = set()
                course_types = set()

                for course in data:
                    if 'department' in course:
                        departments.add(course['department'])
                    if 'course_name' in course and '(' in course['course_name']:
                        course_type = course['course_name'].split('(')[1].split(')')[0].strip()
                        course_types.add(course_type)

                logger.info(f"涵盖 {len(departments)} 个院系")
                logger.info(f"课程类型: {', '.join(course_types)}")

            except Exception as e:
                logger.error(f"读取输出文件时出错: {e}")

            return True
        else:
            logger.error(f"爬虫运行失败: {result.stderr}")
            return False

    except Exception as e:
        logger.error(f"运行爬虫时出错: {e}")
        return False


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='剑桥大学课程爬虫')
    parser.add_argument('--output', '-o', help='输出文件路径')
    parser.add_argument('--log-level', '-l', default='INFO',
                        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'],
                        help='日志级别')
    parser.add_argument('--navigation', '-n', default='direct',
                        choices=['direct', 'subject'],
                        help='导航模式：direct直接爬取课程列表，subject通过专业页面导航')

    args = parser.parse_args()

    # 设置环境
    setup_environment()

    # 运行爬虫
    success = run_spider(args.output, args.log_level, args.navigation)

    if success:
        print("爬虫运行成功")
        sys.exit(0)
    else:
        print("爬虫运行失败")
        sys.exit(1)


if __name__ == '__main__':
    main()