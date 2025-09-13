# university_scraper/utils/config_loader.py
import os
import json
import logging


class ConfigLoader:
    """
    配置加载器，负责加载和验证网站配置
    支持基础配置、模板和配置合并
    """

    def __init__(self, university=None, config_file=None):
        """
        初始化配置加载器

        Args:
            university (str): 大学标识符，用于构建配置文件名
            config_file (str): 完整配置文件路径，优先于university
        """
        self.logger = logging.getLogger(__name__)
        self.config_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            'site_configs'
        )

        # 确定配置文件路径
        self.university = university
        self.config_file = config_file

        if config_file and os.path.exists(config_file):
            self.config_file = config_file
        elif university:
            self.config_file = os.path.join(
                self.config_dir, f"config_{university}.json"
            )

    def load_config(self):
        """
        加载配置文件，支持基础配置和模板

        Returns:
            dict: 配置字典，如果加载失败则返回空字典
        """
        try:
            # 首先加载基础配置
            base_config = {}
            base_config_path = os.path.join(self.config_dir, 'base_config.json')
            if os.path.exists(base_config_path):
                with open(base_config_path, 'r', encoding='utf-8') as f:
                    base_config = json.load(f)

            # 加载网站特定配置
            site_config = {}
            if self.config_file and os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    site_config = json.load(f)

            # 合并配置（网站配置优先）
            config = {**base_config, **site_config}

            # 处理模板引用
            if 'template' in config:
                template_name = config['template']
                template_path = os.path.join(self.config_dir, 'templates', f"{template_name}.json")
                if os.path.exists(template_path):
                    with open(template_path, 'r', encoding='utf-8') as f:
                        template_config = json.load(f)

                    # 递归合并配置（网站配置优先）
                    config = self._deep_merge(template_config, config)

            # 验证配置
            if self._validate_config(config):
                return config
            else:
                return {}

        except Exception as e:
            self.logger.error(f"加载配置文件失败: {e}")
            return {}

    def _deep_merge(self, source, destination):
        """
        深度合并两个字典

        Args:
            source: 源字典
            destination: 目标字典

        Returns:
            合并后的字典
        """
        for key, value in source.items():
            if key in destination:
                if isinstance(value, dict) and isinstance(destination[key], dict):
                    destination[key] = self._deep_merge(value, destination[key])
            else:
                destination[key] = value
        return destination

    def _validate_config(self, config):
        """
        验证配置格式是否正确

        Args:
            config (dict): 配置字典

        Returns:
            bool: 配置是否有效
        """
        # 检查必需的配置项
        required_fields = ['site_name', 'site_type', 'start_urls']
        for field in required_fields:
            if field not in config:
                self.logger.error(f"缺少必需的配置项: {field}")
                return False

        # 检查网站类型
        valid_types = ['static', 'hybrid', 'js', 'form']
        if config['site_type'] not in valid_types:
            self.logger.error(f"无效的网站类型: {config['site_type']}")
            return False

        # 检查起始URL
        if not config['start_urls'] or not isinstance(config['start_urls'], list):
            self.logger.error("起始URL必须是非空列表")
            return False

        # 检查选择器配置
        if 'selectors' not in config or not config['selectors']:
            self.logger.warning("未配置选择器")

        return True

    def get_spider_class(self, spider_module):
        """
        根据配置确定使用哪个爬虫类

        Args:
            spider_module: 爬虫模块，包含所有爬虫类

        Returns:
            class: 爬虫类
        """
        config = self.load_config()
        site_type = config.get('site_type', 'static')

        if site_type == 'static':
            return spider_module.BaseSpider
        elif site_type == 'hybrid':
            return spider_module.HybridSpider
        elif site_type == 'js':
            return spider_module.JsSpider
        elif site_type == 'form':
            return spider_module.FormSpider
        else:
            # 默认使用基础爬虫
            return spider_module.BaseSpider