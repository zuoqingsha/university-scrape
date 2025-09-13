# university_scraper/utils/navigation.py (修改版)

class NavigationManager:
    """
    增强版导航管理器，处理多级导航配置和状态
    支持动态级别、命名灵活性和条件导航
    """

    def __init__(self, navigation_config=None):
        """
        初始化导航管理器

        Args:
            navigation_config (dict): 导航配置
        """
        self.config = navigation_config or {}
        self.levels = self.config.get('levels', [])
        self.level_index_map = self._build_level_index_map()
        self.context = {}  # 存储导航过程中的上下文信息

    def _build_level_index_map(self):
        """构建级别名称到索引的映射"""
        return {level.get('name'): i for i, level in enumerate(self.levels)}

    def has_navigation(self):
        """
        检查是否配置了导航

        Returns:
            bool: 是否有导航配置
        """
        return bool(self.levels)

    def get_level(self, level_identifier):
        """
        获取指定级别的导航配置，支持索引或名称

        Args:
            level_identifier: 级别索引(int)或名称(str)

        Returns:
            dict: 导航级别配置，如果不存在则返回None
        """
        if isinstance(level_identifier, int):
            if 0 <= level_identifier < len(self.levels):
                return self.levels[level_identifier]
        elif isinstance(level_identifier, str):
            # 通过名称查找
            if level_identifier in self.level_index_map:
                return self.levels[self.level_index_map[level_identifier]]
        return None

    def get_next_level(self, current_level_identifier):
        """
        获取下一级导航

        Args:
            current_level_identifier: 当前级别索引(int)或名称(str)

        Returns:
            dict: 下一级导航配置，如果没有下一级则返回None
        """
        current_index = self._get_level_index(current_level_identifier)
        if current_index is None or current_index >= len(self.levels) - 1:
            return None
        return self.levels[current_index + 1]

    def _get_level_index(self, level_identifier):
        """获取级别索引"""
        if isinstance(level_identifier, int):
            if 0 <= level_identifier < len(self.levels):
                return level_identifier
        elif isinstance(level_identifier, str):
            return self.level_index_map.get(level_identifier)
        return None

    def get_target_level(self):
        """
        获取目标级别（标记为is_target的级别）

        Returns:
            dict: 目标级别配置，如果不存在则返回None
        """
        for level in self.levels:
            if level.get('is_target', False):
                return level

        # 如果没有明确标记目标级别，默认最后一级为目标
        if self.levels:
            return self.levels[-1]

        return None

    def should_follow_link(self, url, level_identifier, response=None):
        """
        检查是否应该跟踪链接，支持条件导航

        Args:
            url: 链接URL
            level_identifier: 当前级别标识符
            response: 当前响应对象

        Returns:
            bool: 是否应该跟踪
        """
        level = self.get_level(level_identifier)
        if not level:
            return False

        # 检查URL模式（如果配置了）
        url_pattern = level.get('url_pattern', '')
        if url_pattern and not self._match_pattern(url, url_pattern):
            return False

        # 检查条件（如果配置了）
        condition = level.get('condition', {})
        if condition and response:
            condition_type = condition.get('type')
            condition_value = condition.get('value')

            if condition_type == 'contains':
                # 检查URL是否包含指定字符串
                return condition_value in url
            elif condition_type == 'regex':
                # 使用正则表达式匹配URL
                import re
                return bool(re.search(condition_value, url))
            elif condition_type == 'selector':
                # 检查页面是否包含特定元素
                selector = condition.get('selector')
                selector_type = selector.get('type', 'css')
                selector_value = selector.get('value', '')

                if selector_type == 'css':
                    return bool(response.css(selector_value))
                elif selector_type == 'xpath':
                    return bool(response.xpath(selector_value))

        # 默认跟踪
        return True

    def _match_pattern(self, url, pattern):
        """检查URL是否匹配模式"""
        import re
        return bool(re.search(pattern, url))

    def store_context(self, key, value):
        """存储导航上下文信息"""
        self.context[key] = value

    def get_context(self, key, default=None):
        """获取导航上下文信息"""
        return self.context.get(key, default)

    def get_path_to_level(self, target_level_identifier):
        """
        获取从起始级别到目标级别的路径

        Args:
            target_level_identifier: 目标级别标识符

        Returns:
            list: 导航路径中的级别列表
        """
        target_index = self._get_level_index(target_level_identifier)
        if target_index is None:
            return []
        return self.levels[:target_index + 1]

    def get_breadcrumb_context(self, current_level_identifier):
        """
        获取面包屑导航上下文

        Args:
            current_level_identifier: 当前级别标识符

        Returns:
            list: 从起始到当前级别的导航级别列表
        """
        current_index = self._get_level_index(current_level_identifier)
        if current_index is None:
            return []

        return self.levels[:current_index + 1]

    def add_level(self, name, link_selector, is_target=False, **kwargs):
        """
        添加导航级别，支持更多特性

        Args:
            name (str): 级别名称
            link_selector (dict): 链接选择器配置
            is_target (bool): 是否为目标级别
            **kwargs: 附加配置，如requires_js, wait_for, url_pattern等
        """
        level = {
            'name': name,
            'link_selector': link_selector,
            'is_target': is_target,
        }

        # 添加所有附加参数
        level.update(kwargs)

        self.levels.append(level)

        # 更新索引映射
        self.level_index_map[name] = len(self.levels) - 1

    def update_level(self, level_identifier, **kwargs):
        """
        更新导航级别配置

        Args:
            level_identifier: 级别索引(int)或名称(str)
            **kwargs: 要更新的属性
        """
        index = self._get_level_index(level_identifier)
        if index is not None:
            self.levels[index].update(kwargs)

    def get_alternative_paths(self):
        """
        获取替代导航路径（如果配置了）

        Returns:
            list: 替代路径配置列表
        """
        return self.config.get('alternative_paths', [])

    def clear_levels(self):
        """清空所有导航级别"""
        self.levels = []
        self.level_index_map = {}

    def as_dict(self):
        """
        将导航配置转换为字典

        Returns:
            dict: 导航配置字典
        """
        return {
            'levels': self.levels,
            'alternative_paths': self.config.get('alternative_paths', [])
        }