#!/usr/bin/env python
"""
修复文件名和导入问题的脚本
"""
import os
import sys
import shutil
import re


def rename_files_with_dash(directory):
    """
    重命名目录中所有包含连字符的Python文件，改用下划线
    """
    file_count = 0
    
    for root, dirs, files in os.walk(directory):
        for file in files:
            if file.endswith('.py') and '-' in file:
                old_path = os.path.join(root, file)
                new_file = file.replace('-', '_')
                new_path = os.path.join(root, new_file)
                
                print(f"重命名: {old_path} -> {new_path}")
                
                # 如果目标文件已经存在，先备份
                if os.path.exists(new_path):
                    backup_path = new_path + '.bak'
                    print(f"备份已有文件: {new_path} -> {backup_path}")
                    shutil.copy2(new_path, backup_path)
                
                # 复制文件而不是重命名，这样原始文件仍然存在
                shutil.copy2(old_path, new_path)
                file_count += 1
    
    return file_count


def fix_imports(directory):
    """
    修复Python文件中的导入语句，将带连字符的导入改为下划线
    """
    import_pattern = re.compile(r'from [\.\w]+([\w\-]+) import')
    file_count = 0
    
    for root, dirs, files in os.walk(directory):
        for file in files:
            if file.endswith('.py'):
                file_path = os.path.join(root, file)
                
                # 读取文件内容
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # 查找导入语句中的连字符
                matches = import_pattern.findall(content)
                if any('-' in match for match in matches):
                    # 备份原文件
                    backup_path = file_path + '.bak'
                    shutil.copy2(file_path, backup_path)
                    
                    # 替换连字符为下划线
                    new_content = content
                    for match in matches:
                        if '-' in match:
                            new_match = match.replace('-', '_')
                            new_content = new_content.replace(match, new_match)
                    
                    # 写回文件
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(new_content)
                    
                    print(f"修复导入: {file_path}")
                    file_count += 1
    
    return file_count


def check_scrapy_version():
    """检查Scrapy版本"""
    try:
        import scrapy
        print(f"Scrapy版本: {scrapy.__version__}")
        
        # 检查关键模块
        try:
            from scrapy.loader.processors import TakeFirst
            print("成功导入 scrapy.loader.processors")
        except ImportError:
            print("无法导入 scrapy.loader.processors")
            
            try:
                from itemloaders.processors import TakeFirst
                print("成功导入 itemloaders.processors，这是推荐的导入路径")
            except ImportError:
                print("无法导入 itemloaders.processors")
                print("警告: 处理器模块缺失，可能需要安装 itemloaders 包")
                print("尝试运行: pip install itemloaders")
    
    except ImportError:
        print("Scrapy未安装")
        return False
    
    return True


def main():
    # 设置项目目录
    project_dir = os.path.dirname(os.path.abspath(__file__))
    print(f"项目目录: {project_dir}")
    
    # 检查Scrapy版本
    check_scrapy_version()
    
    # 修复文件名
    renamed = rename_files_with_dash(project_dir)
    print(f"已重命名 {renamed} 个文件")
    
    # 修复导入
    fixed = fix_imports(project_dir)
    print(f"已修复 {fixed} 个文件中的导入语句")
    
    print("\n修复完成。您现在可以尝试运行爬虫:")
    print("python run_cambridge.py --start-splash")


if __name__ == "__main__":
    main()
