# university_scraper/utils/processors.py
import re
from datetime import datetime
import locale


class DataProcessors:
    """
    数据处理器，提供各种数据转换和清洗函数
    """
    
    def __init__(self, processors_config=None):
        """
        初始化数据处理器
        
        Args:
            processors_config (dict): 处理器配置
        """
        self.config = processors_config or {}
        
        # 注册所有处理器
        self.processors = {
            # 文本处理
            'clean_text': self.clean_text,
            'extract_digits': self.extract_digits,
            'extract_first_line': self.extract_first_line,
            'join_lines': self.join_lines,
            
            # 日期处理
            'date_format': self.date_format,
            'extract_year': self.extract_year,
            'semester_to_date': self.semester_to_date,
            
            # 数值处理
            'to_int': self.to_int,
            'to_float': self.to_float,
            'normalize_credits': self.normalize_credits,
            
            # 列表处理
            'split_list': self.split_list,
            'extract_items': self.extract_items,
            
            # 特殊处理
            'extract_course_code': self.extract_course_code,
            'strip_html': self.strip_html,
            'bool_from_text': self.bool_from_text
        }
    
    def get_processor(self, name):
        """
        获取处理器函数
        
        Args:
            name (str): 处理器名称
            
        Returns:
            function: 处理器函数，如果不存在则返回None
        """
        return self.processors.get(name)
    
    def apply_processor(self, name, value, options=None):
        """
        应用处理器函数处理数据
        
        Args:
            name (str): 处理器名称
            value: 要处理的数据
            options (dict): 处理器选项
            
        Returns:
            处理后的数据
        """
        processor = self.get_processor(name)
        if not processor:
            return value
            
        # 传入处理器特定选项
        if options:
            return processor(value, **options)
        
        # 使用默认配置
        processor_config = self.config.get(name, {})
        return processor(value, **processor_config)
    
    # 文本处理器
    @staticmethod
    def clean_text(text, remove_extra_spaces=True, remove_newlines=False):
        """清理文本，移除多余空白"""
        if text is None:
            return ""
            
        text = text.strip()
        
        if remove_extra_spaces:
            text = re.sub(r'\s+', ' ', text)
            
        if remove_newlines:
            text = text.replace('\n', ' ').replace('\r', '')
            
        return text
    
    @staticmethod
    def extract_digits(text):
        """仅提取文本中的数字"""
        if not text:
            return ""
            
        return ''.join(re.findall(r'\d', text))
    
    @staticmethod
    def extract_first_line(text):
        """提取文本第一行"""
        if not text:
            return ""
            
        return text.split('\n')[0].strip()
    
    @staticmethod
    def join_lines(text, separator=' '):
        """将多行文本合并为单行"""
        if not text:
            return ""
            
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        return separator.join(lines)
    
    # 日期处理器
    @staticmethod
    def date_format(text, fmt=None, locale_name='en_US.UTF-8'):
        """将文本转换为标准日期格式"""
        if not text:
            return ""
            
        text = text.strip()
        
        # 常见日期格式模式
        date_patterns = [
            # 2023-01-01 或 2023/01/01
            (r'(\d{4})[-/\.](\d{1,2})[-/\.](\d{1,2})', '%Y-%m-%d'),
            # 01-01-2023 或 01/01/2023
            (r'(\d{1,2})[-/\.](\d{1,2})[-/\.](\d{4})', '%d-%m-%Y'),
            # Jan 01, 2023 或 January 01, 2023
            (r'([A-Za-z]+)\s+(\d{1,2}),?\s+(\d{4})', '%b %d, %Y'),
            # 01 Jan 2023 或 01 January 2023
            (r'(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})', '%d %b %Y'),
        ]
        
        if fmt:
            try:
                # 设置区域以支持不同语言的日期解析
                locale.setlocale(locale.LC_TIME, locale_name)
                # 如果提供了格式，尝试直接解析
                date_obj = datetime.strptime(text, fmt)
                return date_obj.strftime('%Y-%m-%d')
            except (ValueError, locale.Error):
                pass
        
        # 尝试各种模式
        for pattern, fmt in date_patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    # 设置英语环境以解析英文月份名
                    locale.setlocale(locale.LC_TIME, 'en_US.UTF-8')
                    
                    # 从正则表达式组重建日期字符串
                    if fmt == '%Y-%m-%d':
                        date_str = f"{match.group(1)}-{match.group(2)}-{match.group(3)}"
                    elif fmt == '%d-%m-%Y':
                        date_str = f"{match.group(1)}-{match.group(2)}-{match.group(3)}"
                    elif fmt == '%b %d, %Y':
                        date_str = f"{match.group(1)} {match.group(2)}, {match.group(3)}"
                    elif fmt == '%d %b %Y':
                        date_str = f"{match.group(1)} {match.group(2)} {match.group(3)}"
                    
                    date_obj = datetime.strptime(date_str, fmt)
                    return date_obj.strftime('%Y-%m-%d')
                except (ValueError, AttributeError, locale.Error):
                    continue
        
        # 无法解析，返回原始文本
        return text
    
    @staticmethod
    def extract_year(text):
        """从文本中提取年份"""
        if not text:
            return None
            
        match = re.search(r'\b(19|20)\d{2}\b', text)
        if match:
            return int(match.group(0))
        
        return None
    
    @staticmethod
    def semester_to_date(text, semester_map=None):
        """将学期文本转换为日期范围"""
        if not text:
            return ""
            
        # 默认学期映射
        default_map = {
            'spring': {'start': '01-15', 'end': '05-15'},
            'summer': {'start': '05-20', 'end': '08-15'},
            'fall': {'start': '08-20', 'end': '12-15'},
            'winter': {'start': '01-03', 'end': '01-20'}
        }
        
        semester_map = semester_map or default_map
        
        # 查找学期名称和年份
        semester_match = re.search(r'\b(spring|summer|fall|winter)\b', text.lower())
        year_match = re.search(r'\b(19|20)\d{2}\b', text)
        
        if not semester_match or not year_match:
            return text
            
        semester = semester_match.group(1)
        year = year_match.group(0)
        
        if semester in semester_map:
            start = f"{year}-{semester_map[semester]['start']}"
            end = f"{year}-{semester_map[semester]['end']}"
            return f"{start} to {end}"
            
        return text
    
    # 数值处理器
    @staticmethod
    def to_int(value, default=None):
        """转换为整数"""
        if value is None:
            return default
            
        if isinstance(value, str):
            # 移除非数字字符
            digits = re.sub(r'[^\d-]', '', value)
            if digits:
                try:
                    return int(digits)
                except ValueError:
                    pass
        
        try:
            return int(value)
        except (ValueError, TypeError):
            return default
    
    @staticmethod
    def to_float(value, default=None):
        """转换为浮点数"""
        if value is None:
            return default
            
        if isinstance(value, str):
            # 支持逗号作为小数点
            value = value.replace(',', '.')
            # 移除非数字字符(保留小数点和负号)
            digits = re.sub(r'[^\d\.-]', '', value)
            if digits:
                try:
                    return float(digits)
                except ValueError:
                    pass
        
        try:
            return float(value)
        except (ValueError, TypeError):
            return default
    
    @staticmethod
    def normalize_credits(value):
        """标准化学分格式"""
        if not value:
            return None
            
        # 处理范围形式，如"3-4 credits"
        range_match = re.search(r'(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)', str(value))
        if range_match:
            try:
                min_val = float(range_match.group(1))
                max_val = float(range_match.group(2))
                return f"{min_val}-{max_val}"
            except (ValueError, AttributeError):
                pass
        
        # 提取数字
        if isinstance(value, str):
            num_match = re.search(r'(\d+(?:\.\d+)?)', value)
            if num_match:
                try:
                    return float(num_match.group(1))
                except (ValueError, AttributeError):
                    pass
        
        # 尝试直接转换
        try:
            if isinstance(value, str):
                value = value.replace(',', '.')
            return float(value)
        except (ValueError, TypeError):
            return value
    
    # 列表处理器
    @staticmethod
    def split_list(text, delimiter=','):
        """按分隔符分割文本为列表"""
        if not text:
            return []
            
        if isinstance(text, list):
            return text
            
        items = [item.strip() for item in text.split(delimiter) if item.strip()]
        return items
    
    @staticmethod
    def extract_items(items, pattern=None):
        """从列表中提取匹配模式的项"""
        if not items:
            return []
            
        if not pattern:
            return items
            
        if isinstance(items, str):
            items = [item.strip() for item in items.split(',') if item.strip()]
            
        if not isinstance(items, list):
            return []
            
        result = []
        for item in items:
            if re.search(pattern, str(item)):
                result.append(item)
                
        return result
    
    # 特殊处理器
    @staticmethod
    def extract_course_code(text, pattern=None):
        """提取课程代码"""
        if not text:
            return ""
            
        # 默认模式: 字母+数字组合，如CS101, MATH-2021等
        default_pattern = r'([A-Z]{2,4}[-\s]?\d{3,4}[A-Z]?)'
        
        pattern = pattern or default_pattern
        match = re.search(pattern, text)
        
        if match:
            return match.group(1)
            
        return text
    
    @staticmethod
    def strip_html(html):
        """移除HTML标签"""
        if not html:
            return ""
            
        # 替换<br>为换行
        html = re.sub(r'<br\s*/?>|<p\s*/?>', '\n', html)
        
        # 移除所有HTML标签
        text = re.sub(r'<[^>]*>', '', html)
        
        # 处理HTML实体
        text = text.replace('&nbsp;', ' ')
        text = text.replace('&lt;', '<')
        text = text.replace('&gt;', '>')
        text = text.replace('&amp;', '&')
        text = text.replace('&quot;', '"')
        
        # 规范化空白
        text = re.sub(r'\s+', ' ', text)
        
        return text.strip()
    
    @staticmethod
    def bool_from_text(text, true_values=None, false_values=None):
        """将文本转换为布尔值"""
        if text is None:
            return None
            
        if isinstance(text, bool):
            return text
            
        # 默认真值列表
        default_true = ['yes', 'true', 'open', 'available', 'y', 't', '1']
        true_values = true_values or default_true
        
        # 默认假值列表
        default_false = ['no', 'false', 'closed', 'unavailable', 'n', 'f', '0']
        false_values = false_values or default_false
        
        text_lower = str(text).lower().strip()
        
        if text_lower in true_values:
            return True
        elif text_lower in false_values:
            return False
            
        return None
