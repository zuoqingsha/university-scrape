# university_scraper/pipelines.py
import os
import json
import logging
from datetime import datetime
from scrapy.exporters import JsonItemExporter

# university_scraper/pipelines.py 中添加以下代码

import os
import pandas as pd
from datetime import datetime


class ExcelExportPipeline:
    """
    Excel导出管道
    将爬取的数据保存为Excel文件，按大学和日期组织
    """

    def __init__(self, store_path, enable_excel=True):
        self.store_path = store_path
        self.enable_excel = enable_excel
        self.items = {}
        self.logger = logging.getLogger(__name__)

    @classmethod
    def from_crawler(cls, crawler):
        return cls(
            store_path=crawler.settings.get('DATA_STORE_PATH', 'data'),
            enable_excel=crawler.settings.getbool('ENABLE_EXCEL_EXPORT', True)
        )

    def open_spider(self, spider):
        """当爬虫启动时调用"""
        if not self.enable_excel:
            self.logger.info("Excel导出已禁用")
            return

        # 初始化存储项目的字典
        self.items[spider.name] = []
        self.logger.info(f"Excel导出管道已初始化，数据将保存到 {self.store_path}")

    def close_spider(self, spider):
        """当爬虫关闭时调用"""
        if not self.enable_excel or spider.name not in self.items:
            return

        items = self.items[spider.name]
        if not items:
            self.logger.warning(f"没有收集到数据，不创建Excel文件")
            return

        # 确保存储目录存在
        university = getattr(spider, 'university', spider.name)
        university_path = os.path.join(self.store_path, university)
        self._ensure_directory(university_path)

        # 创建日期目录
        date_str = datetime.now().strftime('%Y-%m-%d')

        # 创建DataFrame并导出Excel
        df = pd.DataFrame(items)

        # 为Excel文件创建路径
        excel_file = os.path.join(university_path, f"{date_str}.xlsx")

        try:
            # 导出为Excel
            df.to_excel(excel_file, index=False)
            self.logger.info(f"成功导出 {len(items)} 条数据到Excel: {excel_file}")
        except Exception as e:
            self.logger.error(f"导出Excel文件失败: {e}")

    def process_item(self, item, spider):
        """处理数据项"""
        if self.enable_excel and spider.name in self.items:
            # 将item转换为dict并添加到列表
            self.items[spider.name].append(dict(item))
        return item

    def _ensure_directory(self, path):
        """确保目录存在"""
        if not os.path.exists(path):
            os.makedirs(path)
class UniversityScraperPipeline:
    """
    主数据处理管道
    清洗和标准化从不同网站抓取的课程数据
    """

    # 在 university_scraper/pipelines.py 中修改

    class UniversityScraperPipeline:
        """
        主数据处理管道
        清洗和标准化从不同网站抓取的课程数据
        """

        def __init__(self):
            self.logger = logging.getLogger(__name__)

            # 字段别名映射
            self.field_aliases = {
                # 课程代码类字段
                'course_code': ['course_code', 'ucas', 'course_id', 'course_number'],

                # 课程名称类字段
                'course_name': ['course_name', 'title', 'class_name'],

                # 其他常见的字段映射可以继续添加
                'description': ['description', 'course_description', 'desc', 'class_description'],
                'duration': ['duration', 'course_duration', 'length'],
                'degree': ['degree', 'qualification', 'award'],
            }

            # 反向映射（从别名到标准名）
            self.field_to_standard = {}
            for standard, aliases in self.field_aliases.items():
                for alias in aliases:
                    self.field_to_standard[alias] = standard

        def process_item(self, item, spider):
            """处理数据项，清洗和标准化数据"""
            # 添加元数据
            item['spider'] = spider.name
            item['crawl_time'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

            # 标准化字段名并处理别名
            item = self._standardize_field_names(item)
            item = self._handle_field_aliases(item)

            # 处理常见问题
            item = self._clean_item(item)

            # 验证必需字段
            self._validate_required_fields(item)

            return item

        def _handle_field_aliases(self, item):
            """处理字段别名，将别名映射到标准字段名"""
            standardized_item = {}

            # 复制原始项中的所有字段
            for field, value in item.items():
                standardized_item[field] = value

                # 如果字段是某个标准字段的别名，添加到标准字段中
                if field in self.field_to_standard:
                    standard_field = self.field_to_standard[field]

                    # 如果标准字段已存在，不覆盖
                    if standard_field not in standardized_item or not standardized_item[standard_field]:
                        standardized_item[standard_field] = value

            return standardized_item

        def _standardize_field_names(self, item):
            """标准化字段名"""
            # 字段名映射表（保持不同网站字段名的一致性）
            field_mapping = {
                'course_number': 'course_code',
                'course_id': 'course_code',
                'class_name': 'course_name',
                'title': 'course_name',
                'class_description': 'description',
                'desc': 'description',
                'credit': 'credits',
                'credit_hours': 'credits',
                'instructor': 'instructors',
                'faculty': 'instructors',
                'teacher': 'instructors',
                'prereq': 'prerequisites',
                'pre_req': 'prerequisites',
                'requirements': 'prerequisites',
                'class_schedule': 'schedule',
                'time': 'schedule',
                'meeting_time': 'schedule',
                'room': 'location',
                'building': 'location',
                'classroom': 'location',
                'semester': 'term',
                'session': 'term',
                'academic_term': 'term',
                'dept': 'department',
                'subject': 'department',
                'discipline': 'department',
                'seats': 'available_seats',
                'remaining': 'available_seats',
                'capacity': 'available_seats',
                'status': 'enrollment_status',
                'open': 'enrollment_status',
                'active': 'enrollment_status',
                # 添加为曼彻斯特大学特定的映射
                'ucas': 'course_code'
            }

            # 创建新项，使用标准化字段名
            standardized_item = {}

            for field, value in item.items():
                # 对已知字段使用标准名
                if field in field_mapping:
                    standardized_field = field_mapping[field]
                    # 如果标准字段已存在，仅在原值为空时覆盖
                    if standardized_field in standardized_item and standardized_item[standardized_field]:
                        continue
                    standardized_item[standardized_field] = value
                else:
                    # 对未知字段保持原名
                    standardized_item[field] = value

            return standardized_item

        def _clean_item(self, item):
            """清理和规范化数据项"""
            # 确保字符串值被规范化
            for field, value in item.items():
                if isinstance(value, str):
                    # 移除多余空白
                    item[field] = ' '.join(value.split())

            # 特殊处理：课程代码格式化
            if 'course_code' in item and item['course_code']:
                item['course_code'] = self._format_course_code(item['course_code'])

            # 特殊处理：学分转换为数字
            if 'credits' in item and item['credits']:
                item['credits'] = self._parse_credits(item['credits'])

            # 特殊处理：可用座位数转换为整数
            if 'available_seats' in item and item['available_seats']:
                try:
                    item['available_seats'] = int(str(item['available_seats']).strip())
                except (ValueError, TypeError):
                    # 如果无法转换，保留原始值
                    pass

            # 特殊处理：注册状态转换为布尔值
            if 'enrollment_status' in item and item['enrollment_status']:
                item['enrollment_status'] = self._parse_enrollment_status(item['enrollment_status'])

            return item

        def _format_course_code(self, code):
            """格式化课程代码"""
            if not code:
                return code

            # 移除多余空白
            code = ' '.join(code.split())

            # 尝试标准化常见格式（如 CS101 或 CS 101）
            parts = code.split()
            if len(parts) == 2 and parts[0].isalpha() and parts[1].isdigit():
                # 转换为形如 CS101 的格式
                return f"{parts[0]}{parts[1]}"

            return code

        def _parse_credits(self, credits):
            """解析学分"""
            if not credits:
                return None

            # 如果已经是数字，直接返回
            if isinstance(credits, (int, float)):
                return credits

            credits_str = str(credits).strip()

            # 尝试提取数字部分
            import re
            # 查找形如 "3" 或 "3.5" 或 "3-4" 的模式
            match = re.search(r'(\d+(?:\.\d+)?(?:\s*-\s*\d+(?:\.\d+)?)?)', credits_str)
            if match:
                credit_value = match.group(1)
                # 如果是范围（如 "3-4"），返回范围字符串
                if '-' in credit_value:
                    return credit_value
                # 否则尝试转换为浮点数
                try:
                    return float(credit_value)
                except ValueError:
                    pass

            return credits_str

        def _parse_enrollment_status(self, status):
            """解析注册状态为布尔值"""
            if isinstance(status, bool):
                return status

            if isinstance(status, (int, float)):
                return bool(status)

            status_str = str(status).lower().strip()

            # 常见的"开放"状态表示
            open_status = ['open', 'available', 'yes', 'y', 'true', 't', '1', 'active']
            # 常见的"关闭"状态表示
            closed_status = ['closed', 'unavailable', 'no', 'n', 'false', 'f', '0', 'inactive', 'full']

            if status_str in open_status:
                return True
            elif status_str in closed_status:
                return False

            # 如果无法确定，保留原始值
            return status

        def _validate_required_fields(self, item):
            """验证必需字段"""
            # 数组式验证：任意一个字段存在即可
            required_field_groups = [
                ['course_code', 'ucas'],  # 课程代码组
                ['course_name']  # 课程名称组
            ]

            for field_group in required_field_groups:
                # 检查是否任意一个字段存在
                if not any(field in item and item[field] for field in field_group):
                    self.logger.warning(f"数据项缺少必需字段组: {' 或 '.join(field_group)}")
                    # 记录数据项的URL以便识别问题
                    if 'url' in item:
                        self.logger.warning(f"问题数据项URL: {item['url']}")

class JsonExportPipeline:
    """
    JSON导出管道
    将爬取的数据保存为JSON文件，按大学和日期组织
    """

    def __init__(self, store_path):
        self.store_path = store_path
        self.exporters = {}
        self.logger = logging.getLogger(__name__)

    @classmethod
    def from_crawler(cls, crawler):
        return cls(
            store_path=crawler.settings.get('DATA_STORE_PATH', 'data')
        )

    def open_spider(self, spider):
        """当爬虫启动时调用"""
        # 确保存储目录存在
        self._ensure_directory(self.store_path)

        # 获取大学名称
        university = getattr(spider, 'university', 'unknown')

        # 创建日期目录
        date_str = datetime.now().strftime('%Y-%m-%d')
        university_path = os.path.join(self.store_path, university)
        self._ensure_directory(university_path)

        # 创建导出器
        export_file = os.path.join(university_path, f"{date_str}.json")
        f = open(export_file, 'wb')
        exporter = JsonItemExporter(f, encoding='utf-8', indent=4)
        exporter.start_exporting()

        self.exporters[spider] = {
            'file': f,
            'exporter': exporter
        }

        self.logger.info(f"为爬虫 {spider.name} 创建JSON导出器，数据将保存到 {export_file}")

    def close_spider(self, spider):
        """当爬虫关闭时调用"""
        if spider in self.exporters:
            exporter_data = self.exporters.pop(spider)
            exporter = exporter_data['exporter']
            exporter.finish_exporting()
            f = exporter_data['file']
            f.close()

    def process_item(self, item, spider):
        """处理数据项"""
        if spider in self.exporters:
            self.exporters[spider]['exporter'].export_item(item)
        return item

    def _ensure_directory(self, path):
        """确保目录存在"""
        if not os.path.exists(path):
            os.makedirs(path)


class CsvExportPipeline:
    """
    CSV导出管道
    将爬取的数据保存为CSV文件，可按不同标准组织
    """
    # 这里可以实现类似的CSV导出逻辑


class DatabasePipeline:
    """
    数据库存储管道
    将爬取的数据保存到数据库
    """
    # 这里可以实现数据库存储逻辑
    # 例如使用SQLAlchemy或其他ORM来存储数据
