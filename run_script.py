#!/usr/bin/env python
# run_crawler.py - 爬虫运行脚本
import os
import sys
import time
import logging
import argparse
import subprocess
import importlib.util
from datetime import datetime
import multiprocessing as mp


# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('crawler.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('run_crawler')


def setup_environment():
    """设置运行环境"""
    # 确保脚本可以导入项目模块
    sys.path.insert(0, os.path.abspath('.'))


def get_available_universities():
    """获取可用的大学配置"""
    config_dir = 'site_configs'
    if not os.path.exists(config_dir):
        logger.error(f"配置目录不存在: {config_dir}")
        return []
    
    universities = []
    for filename in os.listdir(config_dir):
        if filename.startswith('config_') and filename.endswith('.json'):
            university = filename[7:-5]  # 去除 'config_' 和 '.json'
            universities.append(university)
    
    return universities


def get_site_type(university):
    """获取网站类型"""
    config_file = f'site_configs/config_{university}.json'
    if not os.path.exists(config_file):
        logger.error(f"配置文件不存在: {config_file}")
        return None
    
    import json
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        return config.get('site_type', 'static')
    except Exception as e:
        logger.error(f"读取配置失败: {e}")
        return None


def run_spider(university, site_type=None, output=None, log_level='INFO'):
    """
    运行爬虫
    
    Args:
        university (str): 大学标识符
        site_type (str): 网站类型，如果为None则自动检测
        output (str): 输出文件路径，如果为None则使用默认路径
        log_level (str): 日志级别
    
    Returns:
        bool: 是否成功运行
    """
    # 如果未指定类型，尝试从配置获取
    if not site_type:
        site_type = get_site_type(university)
        if not site_type:
            logger.error(f"无法确定 {university} 的网站类型")
            return False
    
    # 确定使用哪个爬虫类
    if site_type == 'static':
        spider_name = 'base_spider'
    elif site_type == 'hybrid':
        spider_name = 'hybrid_spider'
    elif site_type == 'js':
        spider_name = 'js_spider'
    elif site_type == 'form':
        spider_name = 'form_spider'
    else:
        logger.error(f"不支持的网站类型: {site_type}")
        return False
    
    # 构建输出文件名
    if not output:
        date_str = datetime.now().strftime('%Y%m%d_%H%M%S')
        output = f"data/{university}_{date_str}.json"
    
    # 确保输出目录存在
    os.makedirs(os.path.dirname(output), exist_ok=True)
    
    # 构建命令
    cmd = [
        'scrapy', 'crawl', spider_name,
        '-a', f'university={university}',
        '--logfile', f'logs/{university}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log',
        '--loglevel', log_level,
        '-o', output
    ]
    
    # 运行爬虫
    logger.info(f"启动爬虫: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode == 0:
        logger.info(f"爬虫成功完成，输出保存到 {output}")
        return True
    else:
        logger.error(f"爬虫失败: {result.stderr}")
        return False


def run_all_spiders(parallel=False, max_workers=None):
    """
    运行所有可用的爬虫
    
    Args:
        parallel (bool): 是否并行运行
        max_workers (int): 最大并行数量，如果为None则使用CPU核心数
    """
    universities = get_available_universities()
    if not universities:
        logger.error("没有找到可用的大学配置")
        return
    
    logger.info(f"找到 {len(universities)} 个大学配置: {', '.join(universities)}")
    
    # 确保日志目录存在
    os.makedirs('logs', exist_ok=True)
    
    if parallel:
        # 确定工作进程数
        if not max_workers:
            max_workers = mp.cpu_count()
        max_workers = min(max_workers, len(universities))
        
        logger.info(f"使用 {max_workers} 个工作进程并行爬取")
        
        # 创建进程池
        with mp.Pool(max_workers) as pool:
            results = []
            for university in universities:
                site_type = get_site_type(university)
                results.append(pool.apply_async(run_spider, (university, site_type)))
            
            # 获取结果
            for i, result in enumerate(results):
                success = result.get()
                logger.info(f"爬虫 {universities[i]} {'成功' if success else '失败'}")
    else:
        # 串行运行
        for university in universities:
            site_type = get_site_type(university)
            success = run_spider(university, site_type)
            logger.info(f"爬虫 {university} {'成功' if success else '失败'}")


def check_splash_service():
    """检查Splash服务是否运行"""
    import requests
    try:
        response = requests.get('http://localhost:8050/_ping')
        if response.status_code == 200 and response.text == 'OK':
            return True
        return False
    except requests.exceptions.ConnectionError:
        return False


def start_splash_service():
    """启动Splash服务"""
    if check_splash_service():
        logger.info("Splash服务已经在运行")
        return True
    
    # 尝试使用Docker启动Splash
    logger.info("尝试启动Splash服务...")
    cmd = ['docker', 'run', '-p', '8050:8050', 'scrapinghub/splash']
    
    try:
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # 等待服务启动
        for _ in range(30):
            if check_splash_service():
                logger.info("Splash服务已启动")
                return True
            time.sleep(1)
        
        logger.error("Splash服务启动超时")
        return False
    except Exception as e:
        logger.error(f"启动Splash服务失败: {e}")
        return False


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='大学课程爬虫运行工具')
    parser.add_argument('--university', '-u', help='要爬取的大学标识符')
    parser.add_argument('--type', '-t', choices=['static', 'hybrid', 'js', 'form'], 
                      help='网站类型 (如果不指定则自动检测)')
    parser.add_argument('--output', '-o', help='输出文件路径')
    parser.add_argument('--log-level', '-l', default='INFO', 
                      choices=['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'],
                      help='日志级别')
    parser.add_argument('--all', '-a', action='store_true', help='爬取所有配置的大学')
    parser.add_argument('--parallel', '-p', action='store_true', help='并行爬取多个大学')
    parser.add_argument('--workers', '-w', type=int, help='并行爬取的最大工作进程数')
    parser.add_argument('--list', action='store_true', help='列出所有可用的大学配置')
    parser.add_argument('--start-splash', action='store_true', help='启动Splash服务')
    
    args = parser.parse_args()
    
    # 设置环境
    setup_environment()
    
    # 如果请求列出所有大学
    if args.list:
        universities = get_available_universities()
        if universities:
            print("可用的大学配置:")
            for university in sorted(universities):
                site_type = get_site_type(university)
                print(f"  - {university} (类型: {site_type})")
        else:
            print("没有找到可用的大学配置")
        return
    
    # 如果请求启动Splash服务
    if args.start_splash:
        if start_splash_service():
            print("Splash服务已启动")
        else:
            print("启动Splash服务失败")
            return
    
    # 检查是否需要Splash服务
    if args.type in ['hybrid', 'js', 'form'] or (
            args.university and get_site_type(args.university) in ['hybrid', 'js', 'form']):
        if not check_splash_service():
            print("警告: Splash服务未运行，这可能导致JavaScript渲染失败")
            start_splash = input("是否尝试启动Splash服务？(y/n): ").lower()
            if start_splash == 'y':
                if not start_splash_service():
                    print("无法启动Splash服务，可能会影响爬取结果")
    
    # 爬取所有大学
    if args.all:
        run_all_spiders(args.parallel, args.workers)
        return
    
    # 爬取单个大学
    if args.university:
        success = run_spider(args.university, args.type, args.output, args.log_level)
        if success:
            print(f"爬虫成功完成")
        else:
            print(f"爬虫失败")
        return
    
    # 如果没有指定操作，显示帮助
    parser.print_help()


if __name__ == '__main__':
    main()
