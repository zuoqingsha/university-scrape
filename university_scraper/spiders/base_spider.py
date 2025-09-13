# university_scraper/spiders/base_spider.py 中整合增强的hooks

import scrapy
from scrapy.loader import ItemLoader
from ..items import CourseItem
from ..utils.config_loader import ConfigLoader
from ..utils.selectors import SelectorManager
from ..utils.navigation import NavigationManager
from ..utils.processors import DataProcessors
from ..utils.scraping_utils import ScrapingUtils, GlobalDataManager
from ..hooks.spider_hooks import EnhancedSpiderHooks


class BaseSpider(scrapy.Spider, EnhancedSpiderHooks):
    """
    增强版基础爬虫类，整合了扩展的钩子系统
    """

    def __init__(self, university=None, config_file=None, *args, **kwargs):
        super(BaseSpider, self).__init__(*args, **kwargs)

        # 加载配置
        self.config_loader = ConfigLoader(university, config_file)
        self.config = self.config_loader.load_config()

        # 设置爬虫名称
        if university:
            self.name = f"spider_{university}"

        # 检查select_navigation_path钩子
        custom_nav = self.select_navigation_path()
        if custom_nav:
            self.navigation_manager = NavigationManager(custom_nav)
        else:
            self.navigation_manager = NavigationManager(self.config.get('navigation', {}))

        # 初始化组件
        self.selector_manager = SelectorManager(
            self.config.get('selectors', {}),
            self.config.get('advanced_extractors', {})
        )
        self.data_processors = DataProcessors(self.config.get('processors', {}))

        # 初始化工具类
        self.scraping_utils = ScrapingUtils()
        self.global_data_manager = GlobalDataManager()

        # 设置外部页面状态
        self.external_pages = self.config.get('external_pages', [])
        self.external_pages_count = len(self.external_pages)
        self.external_pages_processed = 0

        # 设置起始URL
        if 'start_urls' in self.config:
            self.start_urls = self.config['start_urls']

        # 当前处理的项目加载器
        self.current_item_loader = None

        # 设置会话 - 使用 setup_session 钩子
        self.session = self.setup_session(None)

        # 调用初始化钩子
        self.before_start_crawler()

    def start_requests(self):
        """主流程入口，根据配置和钩子决定如何开始爬取"""
        # 检查是否需要处理外部页面
        if self.external_pages:
            return self.process_external_pages()

        # 直接开始主爬取
        return self.start_main_crawl()

    def process_external_pages(self):
        """处理外部页面"""
        requests = []
        for i, page_config in enumerate(self.external_pages):
            url = page_config.get('url')
            if url:
                self.logger.info(f"请求外部页面: {url}")

                # 应用URL转换器钩子
                transformed_url = self.url_transformer(url)
                if transformed_url:
                    url = transformed_url

                # 配置请求参数钩子
                request_params = self.configure_request_parameters(url)
                if request_params:
                    url, params, headers, cookies = request_params
                    req = scrapy.Request(
                        url=url,
                        callback=self.parse_external_page,
                        meta={'page_config': page_config},
                        headers=headers,
                        cookies=cookies
                    )
                else:
                    req = scrapy.Request(
                        url=url,
                        callback=self.parse_external_page,
                        meta={'page_config': page_config}
                    )
                requests.append(req)
        return requests

    def parse_external_page(self, response):
        """解析外部页面，提取全局数据"""
        # 预处理响应
        processed_response = self.preprocess_response(response)
        if processed_response:
            response = processed_response

        # 检测无效页面
        if self.detect_invalid_page(response) is True:
            error_handling = self.handle_error_page(response)
            if error_handling:
                return error_handling

        page_config = response.meta.get('page_config', {})
        field = page_config.get('field')
        method_name = page_config.get('method')
        params = page_config.get('params', {})

        if field and method_name:
            # 获取提取方法
            method = getattr(self.scraping_utils, method_name, None)
            if method:
                # 调用提取方法
                value = method(response, **params)
                if value:
                    # 存储提取的数据
                    self.global_data_manager.store_global_data(field, value)
                    summary = value[:50] + "..." if len(value) > 50 else value
                    self.logger.info(f"从外部页面提取 {field}: {summary}")

        # 增加已处理计数
        self.external_pages_processed += 1

        # 检查是否所有外部页面都已处理
        if self.external_pages_processed >= self.external_pages_count:
            self.logger.info(f"所有 {self.external_pages_count} 个外部页面处理完成")

            # 调用钩子
            custom_result = self.after_external_pages({})
            if custom_result:
                return custom_result

            # 默认行为：开始主爬取
            return self.start_main_crawl()

    def start_main_crawl(self):
        """开始主要爬取逻辑"""
        # 检查是否使用导航系统
        if self.navigation_manager.has_navigation():
            requests = []
            for url in self.start_urls:
                # 应用URL转换器钩子
                transformed_url = self.url_transformer(url)
                if transformed_url:
                    url = transformed_url

                # 检查URL过滤器钩子
                if self.url_filter(url, 0) is False:
                    continue

                # 配置请求参数钩子
                request_params = self.configure_request_parameters(url)
                if request_params:
                    url, params, headers, cookies = request_params
                    req = scrapy.Request(
                        url=url,
                        callback=self._handle_navigation,
                        meta={'navigation_level': 0},
                        headers=headers,
                        cookies=cookies
                    )
                else:
                    req = scrapy.Request(
                        url=url,
                        callback=self._handle_navigation,
                        meta={'navigation_level': 0}
                    )
                requests.append(req)
            return requests

        # 默认使用简单爬取
        return [scrapy.Request(
            url=url,
            callback=self.parse
        ) for url in self.start_urls]

    def parse(self, response):
        """默认解析方法，对于没有导航配置的网站"""
        # 优先使用自定义解析功能
        custom_parse_result = self.custom_parse_function(response)
        if custom_parse_result is not None:
            return custom_parse_result

        return self._parse_target_page(response)

    def _handle_navigation(self, response, current_level=0):
        """处理多级导航"""
        # 预处理响应
        processed_response = self.preprocess_response(response)
        if processed_response:
            response = processed_response

        # 检测无效页面
        if self.detect_invalid_page(response) is True:
            error_handling = self.handle_error_page(response)
            if error_handling:
                return error_handling

        # 从meta获取当前级别
        if response.meta and 'navigation_level' in response.meta:
            current_level = response.meta.get('navigation_level')

        # 调用钩子允许自定义导航
        custom_nav = self.customize_navigation(response, current_level)
        if custom_nav:
            return custom_nav

        navigation_info = self.navigation_manager.get_level(current_level)

        if not navigation_info:
            self.logger.error(f"导航级别配置错误: {current_level}")
            return

        # 如果当前是目标级别，则解析目标页面
        if navigation_info.get('is_target', False):
            return self._parse_target_page(response)

        # 检查分页
        pagination_result = self.handle_pagination(response)
        if pagination_result:
            return pagination_result

        # 否则提取链接并导航到下一级
        custom_links = self.modify_link_extraction(response, current_level, navigation_info.get('link_selector'))
        if custom_links:
            links = custom_links
        else:
            links = self._extract_navigation_links(response, navigation_info)

        results = []
        for link in links:
            # 应用URL转换器钩子
            transformed_link = self.url_transformer(link, response)
            if transformed_link:
                link = transformed_link

            # 应用URL过滤器钩子
            if self.url_filter(link, current_level + 1) is False:
                continue

            # 传递当前导航上下文到下一级
            meta = {
                'navigation_level': current_level + 1,
                'parent_url': response.url,
                'parent_level': navigation_info.get('name', str(current_level))
            }

            # 配置请求参数钩子
            request_params = self.configure_request_parameters(link)
            if request_params:
                link, params, headers, cookies = request_params
                req = response.follow(
                    link,
                    callback=self._continue_navigation,
                    meta=meta,
                    headers=headers,
                    cookies=cookies
                )
            else:
                req = response.follow(
                    link,
                    callback=self._continue_navigation,
                    meta=meta
                )
            results.append(req)

        return results

    def _continue_navigation(self, response):
        """继续导航到下一级"""
        current_level = response.meta.get('navigation_level', 0)
        return self._handle_navigation(response, current_level)

    def _extract_navigation_links(self, response, navigation_info):
        """提取导航链接"""
        selector_info = navigation_info.get('link_selector', {})
        selector_type = selector_info.get('type', 'css')
        selector_value = selector_info.get('value', '')

        if not selector_value:
            self.logger.error(f"导航选择器未配置")
            return []

        links = []
        if selector_type == 'css':
            links = response.css(selector_value).getall()
        elif selector_type == 'xpath':
            links = response.xpath(selector_value).getall()

        # 应用链接过滤
        link_filter = navigation_info.get('link_filter', {})
        if link_filter:
            filter_type = link_filter.get('type')
            filter_value = link_filter.get('value')

            if filter_type == 'contains':
                links = [link for link in links if filter_value in link]
            elif filter_type == 'regex':
                import re
                pattern = re.compile(filter_value)
                links = [link for link in links if pattern.search(link)]
            elif filter_type == 'limit':
                # 限制链接数量
                try:
                    limit = int(filter_value)
                    links = links[:limit]
                except (ValueError, TypeError):
                    pass

        return links

    def _parse_target_page(self, response):
        """解析目标页面（如课程详情页）"""
        # 检查是否有专用的课程详情提取钩子
        course_details = self.extract_course_details(response)
        if course_details:
            return course_details

        # 预处理响应
        processed_response = self.preprocess_response(response)
        if processed_response:
            response = processed_response

        # 检测无效页面
        if self.detect_invalid_page(response) is True:
            error_handling = self.handle_error_page(response)
            if error_handling:
                return error_handling

        # 检查是否有需要处理的AJAX数据
        ajax_data = None
        if 'application/json' in response.headers.get('Content-Type', b'').decode('utf-8', 'ignore'):
            try:
                import json
                ajax_data = json.loads(response.text)
                ajax_result = self.handle_ajax_data(response, ajax_data)
                if ajax_result:
                    return ajax_result
            except:
                pass

        loader = ItemLoader(item=CourseItem(), response=response)

        # 设置当前加载器，以便辅助方法可以使用它
        self.current_item_loader = loader

        # 从meta获取上下文信息（如果有）
        context = response.meta

        # 调用钩子
        self.before_parse_item(response, loader)

        # 提取所有标准字段
        for field, selector in self.selector_manager.get_all_fields():
            self._extract_field(response, loader, field, selector)

        # 提取所有使用高级提取器的字段
        for field, extractor in self.selector_manager.get_all_advanced_extractors():
            self.selector_manager.apply_advanced_extractor(response, field, extractor, loader)

        # 提取特定类型的信息（如入学要求、课程结构、费用信息）
        self._extract_specialized_content(response, loader, context)

        # 处理上下文数据（如父页面信息）
        if 'parent_url' in context:
            loader.add_value('source_url', context['parent_url'])

        # 添加当前页面URL
        loader.add_value('url', response.url)

        # 加载项目
        item = loader.load_item()

        # 使用全局数据丰富项目
        enriched_item = self.global_data_manager.enrich_item(item)

        # 清除当前加载器引用
        self.current_item_loader = None

        # 调用后处理钩子
        return self.after_parse_item(enriched_item)

    def _extract_specialized_content(self, response, loader, context):
        """提取特定类型的内容，如入学要求、课程结构、费用信息等"""
        # 提取课程结构信息
        structure_info = self.extract_program_structure(response, context)
        if structure_info:
            for field, value in structure_info.items():
                loader.add_value(field, value)

        # 提取入学要求信息
        entry_info = self.extract_entry_requirements(response, context)
        if entry_info:
            for field, value in entry_info.items():
                loader.add_value(field, value)

        # 提取费用信息
        fees_info = self.extract_fees_information(response, context)
        if fees_info:
            for field, value in fees_info.items():
                loader.add_value(field, value)

    # 在university_scraper/spiders/base_spider.py文件中添加以下方法

    def extract_by_heading(self, response, field, heading_text, heading_tags=None, until_next_heading=True):
        """
        从页面中提取标题后的内容并添加到项目加载器

        Args:
            response (Response): Scrapy response对象
            field (str): 要添加内容的字段名
            heading_text (str): 要查找的标题文本
            heading_tags (list, optional): 要考虑的标题标签列表
            until_next_heading (bool): 是否提取到下一个标题为止

        Returns:
            str: 提取的内容
        """
        content = self.scraping_utils.extract_by_heading(
            response,
            heading_text,
            heading_tags,
            until_next_heading
        )

        # 如果有内容且有当前加载器，添加到加载器
        if content and self.current_item_loader:
            self.current_item_loader.add_value(field, content)

        return content

    def _extract_field(self, response, loader, field, selector_info):
        """提取字段值"""
        selector_type = selector_info.get('type', 'css')
        selector_value = selector_info.get('value', '')
        mode = selector_info.get('mode', 'static')

        # 跳过需要动态渲染的字段，它们将在子类中处理
        if mode != 'static':
            return

        if not selector_value:
            return

        # 处理选择器类型
        if selector_type == 'css':
            loader.add_css(field, selector_value)
        elif selector_type == 'xpath':
            loader.add_xpath(field, selector_value)
        else:
            self.logger.warning(f"不支持的选择器类型: {selector_type}")

        # 应用字段处理器
        processors = selector_info.get('processors', [])
        for processor_name in processors:
            processor_func = self.data_processors.get_processor(processor_name)
            if processor_func:
                # 这里简化了处理流程，实际情况可能需要更复杂的逻辑
                pass

    def closed(self, reason):
        """爬虫关闭时回调"""
        self.before_close_crawler(reason)