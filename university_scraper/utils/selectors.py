# university_scraper/utils/selectors.py
from university_scraper.utils.scraping_utils import ScrapingUtils


class SelectorManager:
    """
    选择器管理器，负责处理和应用选择器配置
    支持基本选择器和高级提取器
    """
    
    def __init__(self, selectors=None, advanced_extractors=None):
        """
        初始化选择器管理器
        
        Args:
            selectors (dict): 选择器配置字典
            advanced_extractors (dict): 高级提取器配置字典
        """
        self.selectors = selectors or {}
        self.advanced_extractors = advanced_extractors or {}
        self.scraping_utils = ScrapingUtils()
    
    def get_selector(self, field):
        """
        获取指定字段的选择器
        
        Args:
            field (str): 字段名称
            
        Returns:
            dict: 选择器配置
        """
        return self.selectors.get(field, {})
    
    def get_all_fields(self):
        """
        获取所有字段及其选择器
        
        Returns:
            list: (字段名, 选择器配置) 元组列表
        """
        return [(field, selector) for field, selector in self.selectors.items()]
    
    def add_selector(self, field, selector_type, value, mode='static', processors=None):
        """
        添加或更新选择器
        
        Args:
            field (str): 字段名称
            selector_type (str): 选择器类型，'css'或'xpath'
            value (str): 选择器表达式
            mode (str): 提取模式，'static'、'js'或'custom'
            processors (list): 数据处理器列表
        """
        self.selectors[field] = {
            'type': selector_type,
            'value': value,
            'mode': mode
        }
        
        if processors:
            self.selectors[field]['processors'] = processors
    
    def add_multi_stage_selector(self, field, stages):
        """
        添加多阶段选择器（用于复杂提取）
        
        Args:
            field (str): 字段名称
            stages (list): 选择器阶段列表，每个阶段是一个选择器配置
        """
        self.selectors[field] = {
            'type': 'multi',
            'stages': stages
        }
    
    def get_js_selectors(self):
        """
        获取所有需要JavaScript渲染的选择器
        
        Returns:
            list: (字段名, 选择器配置) 元组列表
        """
        return [(field, selector) for field, selector in self.selectors.items() 
                if selector.get('mode') == 'js']
    
    def get_static_selectors(self):
        """
        获取所有静态选择器
        
        Returns:
            list: (字段名, 选择器配置) 元组列表
        """
        return [(field, selector) for field, selector in self.selectors.items() 
                if selector.get('mode', 'static') == 'static']
    
    def remove_selector(self, field):
        """
        移除选择器
        
        Args:
            field (str): 字段名称
        """
        if field in self.selectors:
            del self.selectors[field]
    
    def update_from_dict(self, selectors_dict):
        """
        从字典更新选择器
        
        Args:
            selectors_dict (dict): 选择器配置字典
        """
        if not selectors_dict:
            return
            
        for field, selector in selectors_dict.items():
            self.selectors[field] = selector
    
    def validate_selectors(self):
        """
        验证所有选择器配置
        
        Returns:
            bool: 所有选择器是否有效
            list: 无效选择器的问题列表
        """
        valid = True
        issues = []
        
        for field, selector in self.selectors.items():
            if 'type' not in selector:
                issues.append(f"字段 '{field}' 未指定选择器类型")
                valid = False
                continue
                
            if selector['type'] not in ['css', 'xpath', 'multi']:
                issues.append(f"字段 '{field}' 的选择器类型无效: {selector['type']}")
                valid = False
                
            if selector['type'] != 'multi' and 'value' not in selector:
                issues.append(f"字段 '{field}' 未指定选择器值")
                valid = False
                
            if selector['type'] == 'multi':
                if 'stages' not in selector or not selector['stages']:
                    issues.append(f"字段 '{field}' 的多阶段选择器未定义阶段")
                    valid = False
                    
        return valid, issues
    
    def as_dict(self):
        """
        将选择器配置转换为字典
        
        Returns:
            dict: 选择器配置字典
        """
        return self.selectors
    
    # 以下是新增的高级提取器相关方法
    
    def get_advanced_extractor(self, field):
        """
        获取指定字段的高级提取器
        
        Args:
            field (str): 字段名称
            
        Returns:
            dict: 高级提取器配置
        """
        return self.advanced_extractors.get(field, {})
    
    def get_all_advanced_extractors(self):
        """
        获取所有高级提取器
        
        Returns:
            list: (字段名, 提取器配置) 元组列表
        """
        return [(field, extractor) for field, extractor in self.advanced_extractors.items()]
    
    def add_advanced_extractor(self, field, method, params=None):
        """
        添加高级提取器
        
        Args:
            field (str): 字段名称
            method (str): 提取方法名称，如'extract_by_heading'
            params (dict): 方法参数
        """
        self.advanced_extractors[field] = {
            'method': method,
            'params': params or {}
        }
    
    def remove_advanced_extractor(self, field):
        """
        移除高级提取器
        
        Args:
            field (str): 字段名称
        """
        if field in self.advanced_extractors:
            del self.advanced_extractors[field]
    
    def update_advanced_extractors_from_dict(self, extractors_dict):
        """
        从字典更新高级提取器
        
        Args:
            extractors_dict (dict): 高级提取器配置字典
        """
        if not extractors_dict:
            return
            
        for field, extractor in extractors_dict.items():
            self.advanced_extractors[field] = extractor
    
    def apply_advanced_extractor(self, response, field, extractor_info, loader=None):
        """
        应用高级提取器
        
        Args:
            response (Response): Scrapy响应对象
            field (str): 字段名称
            extractor_info (dict): 提取器配置
            loader (ItemLoader, optional): 项目加载器
            
        Returns:
            提取的值，如果提供了loader则返回None（值已添加到loader）
        """
        method_name = extractor_info.get('method')
        params = extractor_info.get('params', {})
        
        if not method_name:
            return None
        
        # 获取提取方法
        method = getattr(self.scraping_utils, method_name, None)
        if not method:
            return None
        
        # 调用提取方法
        try:
            value = method(response, **params)
            
            # 如果提供了loader，添加值
            if loader and value:
                loader.add_value(field, value)
                return None
            
            return value
        except Exception as e:
            # 记录错误但不中断处理
            print(f"应用高级提取器 '{method_name}' 到字段 '{field}' 时出错: {e}")
            return None
