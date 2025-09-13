#!/usr/bin/env python
# config_generator.py - 配置生成工具
import os
import sys
import json
import argparse
import logging
from urllib.parse import urlparse


# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('config_generator')


def create_config(university, site_type, url, output_dir='site_configs'):
    """
    创建新的网站配置
    
    Args:
        university (str): 大学标识符
        site_type (str): 网站类型 (static/hybrid/js/form)
        url (str): 起始URL
        output_dir (str): 输出目录
    
    Returns:
        str: 创建的配置文件路径
    """
    # 确保输出目录存在
    os.makedirs(output_dir, exist_ok=True)
    
    # 检查网站类型
    if site_type not in ['static', 'hybrid', 'js', 'form']:
        logger.error(f"无效的网站类型: {site_type}")
        print(f"无效的网站类型: {site_type}")
        print("有效类型: static, hybrid, js, form")
        return None
    
    # 构建域名
    parsed_url = urlparse(url)
    domain = parsed_url.netloc
    
    # 获取模板路径
    template_dir = os.path.join(output_dir, 'templates')
    template_file = os.path.join(template_dir, f"{site_type}_template.json")
    
    # 目标路径
    target_file = os.path.join(output_dir, f"config_{university}.json")
    
    # 检查是否已存在
    if os.path.exists(target_file):
        overwrite = input(f"配置文件 {target_file} 已存在。是否覆盖？(y/n): ").lower()
        if overwrite != 'y':
            print("操作已取消")
            return None
    
    try:
        # 如果模板存在，使用模板
        if os.path.exists(template_file):
            with open(template_file, 'r', encoding='utf-8') as f:
                template = json.load(f)
            
            # 更新模板
            template['site_name'] = university
            template['start_urls'] = [url]
            
            with open(target_file, 'w', encoding='utf-8') as f:
                json.dump(template, f, indent=2, ensure_ascii=False)
            
            logger.info(f"已创建配置文件: {target_file}")
            print(f"已创建配置文件: {target_file}")
            return target_file
        else:
            # 如果模板不存在，创建基本配置
            logger.warning(f"模板文件 {template_file} 不存在，将创建基本配置")
            print(f"模板文件 {template_file} 不存在，将创建基本配置")
            
            basic_config = {
                "site_name": university,
                "site_type": site_type,
                "start_urls": [url],
                "selectors": {
                    "course_code": {
                        "type": "css",
                        "value": "",
                        "mode": "static" if site_type != "js" else None
                    },
                    "course_name": {
                        "type": "css",
                        "value": "",
                        "mode": "static" if site_type != "js" else None
                    },
                    "description": {
                        "type": "css",
                        "value": "",
                        "mode": "static" if site_type != "js" else None
                    },
                    "credits": {
                        "type": "css",
                        "value": "",
                        "mode": "static" if site_type != "js" else None
                    }
                },
                "navigation": {
                    "levels": []
                },
                "settings": {
                    "download_delay": 1.0,
                    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
                }
            }
            
            # 添加特定类型的附加配置
            if site_type == "hybrid":
                basic_config["settings"]["use_splash"] = True
                basic_config["settings"]["splash_wait"] = 2
            elif site_type == "js":
                basic_config["settings"]["splash_wait"] = 3
                basic_config["settings"]["wait_for_selectors"] = []
            elif site_type == "form":
                basic_config["form"] = {
                    "fixed_params": {},
                    "submit": {
                        "method": "GET"
                    },
                    "result_type": "list",
                    "has_pagination": False
                }
            
            with open(target_file, 'w', encoding='utf-8') as f:
                json.dump(basic_config, f, indent=2, ensure_ascii=False)
            
            logger.info(f"已创建基本配置文件: {target_file}")
            print(f"已创建基本配置文件: {target_file}")
            return target_file
                
    except Exception as e:
        logger.error(f"创建配置失败: {e}")
        print(f"创建配置失败: {e}")
        return None


def update_selector(config_file, field, selector_type, value, mode=None):
    """
    更新配置文件中的选择器
    
    Args:
        config_file (str): 配置文件路径
        field (str): 字段名称
        selector_type (str): 选择器类型 (css/xpath)
        value (str): 选择器值
        mode (str): 提取模式 (static/js)
    """
    if not os.path.exists(config_file):
        logger.error(f"配置文件不存在: {config_file}")
        print(f"配置文件不存在: {config_file}")
        return False
    
    try:
        # 读取现有配置
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        # 确保有selectors部分
        if 'selectors' not in config:
            config['selectors'] = {}
        
        # 更新选择器
        if field not in config['selectors']:
            config['selectors'][field] = {}
        
        config['selectors'][field]['type'] = selector_type
        config['selectors'][field]['value'] = value
        
        # 如果提供了模式，更新模式
        if mode and config.get('site_type') != 'js':  # JS类型不需要指定模式
            config['selectors'][field]['mode'] = mode
        
        # 保存更新后的配置
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        logger.info(f"已更新字段 '{field}' 的选择器")
        print(f"已更新字段 '{field}' 的选择器")
        return True
        
    except Exception as e:
        logger.error(f"更新选择器失败: {e}")
        print(f"更新选择器失败: {e}")
        return False


def add_navigation_level(config_file, name, selector_type, value, is_target=False, requires_js=False):
    """
    添加导航级别
    
    Args:
        config_file (str): 配置文件路径
        name (str): 级别名称
        selector_type (str): 链接选择器类型 (css/xpath)
        value (str): 链接选择器值
        is_target (bool): 是否为目标级别
        requires_js (bool): 是否需要JavaScript渲染
    """
    if not os.path.exists(config_file):
        logger.error(f"配置文件不存在: {config_file}")
        print(f"配置文件不存在: {config_file}")
        return False
    
    try:
        # 读取现有配置
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        # 确保有navigation部分
        if 'navigation' not in config:
            config['navigation'] = {'levels': []}
        elif 'levels' not in config['navigation']:
            config['navigation']['levels'] = []
        
        # 创建新的导航级别
        new_level = {
            'name': name,
            'link_selector': {
                'type': selector_type,
                'value': value
            },
            'is_target': is_target
        }
        
        # 如果需要JS渲染，添加标志
        if requires_js:
            new_level['requires_js'] = True
        
        # 添加到导航级别列表
        config['navigation']['levels'].append(new_level)
        
        # 保存更新后的配置
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        logger.info(f"已添加导航级别 '{name}'")
        print(f"已添加导航级别 '{name}'")
        return True
        
    except Exception as e:
        logger.error(f"添加导航级别失败: {e}")
        print(f"添加导航级别失败: {e}")
        return False


def setup_form_config(config_file, method, fixed_params=None, result_type="list"):
    """
    设置表单配置
    
    Args:
        config_file (str): 配置文件路径
        method (str): 表单提交方法 (GET/POST)
        fixed_params (dict): 固定参数
        result_type (str): 结果类型 (list/detail)
    """
    if not os.path.exists(config_file):
        logger.error(f"配置文件不存在: {config_file}")
        print(f"配置文件不存在: {config_file}")
        return False
    
    try:
        # 读取现有配置
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        # 检查网站类型
        if config.get('site_type') != 'form':
            logger.error(f"网站类型不是'form'，无法设置表单配置")
            print(f"网站类型不是'form'，无法设置表单配置")
            return False
        
        # 确保有form部分
        if 'form' not in config:
            config['form'] = {}
        
        # 更新表单配置
        config['form']['submit'] = {
            'method': method.upper()
        }
        
        if fixed_params:
            config['form']['fixed_params'] = fixed_params
        
        config['form']['result_type'] = result_type
        
        # 保存更新后的配置
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        
        logger.info(f"已设置表单配置")
        print(f"已设置表单配置")
        return True
        
    except Exception as e:
        logger.error(f"设置表单配置失败: {e}")
        print(f"设置表单配置失败: {e}")
        return False


def show_config_template(site_type):
    """
    显示配置模板
    
    Args:
        site_type (str): 网站类型 (static/hybrid/js/form)
    """
    template_dir = os.path.join('site_configs', 'templates')
    template_file = os.path.join(template_dir, f"{site_type}_template.json")
    
    if not os.path.exists(template_file):
        print(f"模板文件不存在: {template_file}")
        return
    
    try:
        with open(template_file, 'r', encoding='utf-8') as f:
            template = json.load(f)
        
        print(json.dumps(template, indent=2, ensure_ascii=False))
    except Exception as e:
        print(f"读取模板失败: {e}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='大学课程爬虫配置生成器')
    subparsers = parser.add_subparsers(dest='command', help='命令')
    
    # 创建配置命令
    create_parser = subparsers.add_parser('create', help='创建新的网站配置')
    create_parser.add_argument('university', help='大学标识符 (例如: harvard)')
    create_parser.add_argument('site_type', choices=['static', 'hybrid', 'js', 'form'], 
                              help='网站类型')
    create_parser.add_argument('url', help='起始URL')
    create_parser.add_argument('--output', default='site_configs', help='输出目录')
    
    # 更新选择器命令
    update_parser = subparsers.add_parser('update', help='更新配置中的选择器')
    update_parser.add_argument('config_file', help='配置文件路径')
    update_parser.add_argument('field', help='字段名称')
    update_parser.add_argument('selector_type', choices=['css', 'xpath'], help='选择器类型')
    update_parser.add_argument('value', help='选择器值')
    update_parser.add_argument('--mode', choices=['static', 'js'], default='static', 
                             help='提取模式 (仅适用于hybrid类型)')
    
    # 添加导航级别命令
    nav_parser = subparsers.add_parser('add_nav', help='添加导航级别')
    nav_parser.add_argument('config_file', help='配置文件路径')
    nav_parser.add_argument('name', help='级别名称 (例如: department, course)')
    nav_parser.add_argument('selector_type', choices=['css', 'xpath'], help='链接选择器类型')
    nav_parser.add_argument('value', help='链接选择器值')
    nav_parser.add_argument('--target', action='store_true', help='设为目标级别')
    nav_parser.add_argument('--js', action='store_true', help='需要JavaScript渲染')
    
    # 设置表单配置命令
    form_parser = subparsers.add_parser('setup_form', help='设置表单配置')
    form_parser.add_argument('config_file', help='配置文件路径')
    form_parser.add_argument('method', choices=['get', 'post', 'GET', 'POST'], help='表单提交方法')
    form_parser.add_argument('--params', help='固定参数 (JSON格式)')
    form_parser.add_argument('--result_type', choices=['list', 'detail'], default='list', 
                            help='结果类型')
    
    # 显示模板命令
    template_parser = subparsers.add_parser('show_template', help='显示配置模板')
    template_parser.add_argument('site_type', choices=['static', 'hybrid', 'js', 'form'], 
                                help='网站类型')
    
    # 解析命令行参数
    args = parser.parse_args()
    
    # 如果没有指定命令，显示帮助
    if not args.command:
        parser.print_help()
        return
    
    # 执行命令
    if args.command == 'create':
        create_config(args.university, args.site_type, args.url, args.output)
    elif args.command == 'update':
        update_selector(args.config_file, args.field, args.selector_type, args.value, args.mode)
    elif args.command == 'add_nav':
        add_navigation_level(args.config_file, args.name, args.selector_type, args.value, 
                            args.target, args.js)
    elif args.command == 'setup_form':
        fixed_params = None
        if args.params:
            try:
                fixed_params = json.loads(args.params)
            except json.JSONDecodeError:
                print("错误: 参数必须是有效的JSON格式")
                return
        setup_form_config(args.config_file, args.method, fixed_params, args.result_type)
    elif args.command == 'show_template':
        show_config_template(args.site_type)


if __name__ == '__main__':
    main()
