# university_scraper/spiders/hybrid_spider.py
import scrapy
from scrapy_splash import SplashRequest
from .base_spider import BaseSpider


class HybridSpider(BaseSpider):
    """
    混合型爬虫 - 处理主体静态但含有少量动态内容的网站
    两阶段爬取:
    1. 静态阶段：提取所有静态内容
    2. 动态阶段：仅对需要JS渲染的字段执行浏览器渲染
    """
    
    def __init__(self, *args, **kwargs):
        super(HybridSpider, self).__init__(*args, **kwargs)
        # 检查是否配置了Splash
        self.use_splash = self.config.get('settings', {}).get('use_splash', True)
        self.splash_wait = self.config.get('settings', {}).get('splash_wait', 2)
    
    def start_requests(self):
        """重写起始请求方法以支持混合模式"""
        for url in self.start_urls:
            # 首先以静态模式爬取
            yield scrapy.Request(url, self.parse)
    
    def _parse_target_page(self, response):
        """重写目标页面解析方法，添加动态内容处理"""
        # 首先处理静态内容
        item = super()._parse_target_page(response)
        
        # 检查是否有需要JS渲染的字段
        js_fields = self._get_js_fields()
        
        if js_fields and self.use_splash:
            # 如果有需要JS渲染的字段，创建第二阶段请求
            return self._request_js_rendering(response.url, item, js_fields)
        
        return item
    
    def _request_js_rendering(self, url, item, js_fields):
        """创建JS渲染请求"""
        # 构建Splash Lua脚本以等待特定元素
        wait_elements = []
        for _, selector in js_fields:
            if 'wait_for' in selector:
                wait_elements.append(selector['wait_for'])
        
        lua_script = """
        function main(splash, args)
            splash:set_user_agent(splash.args.ua)
            splash:go(splash.args.url)
            splash:wait(splash.args.wait)
            
            -- 等待特定元素加载
            for _, selector in ipairs(splash.args.wait_elements or {}) do
                splash:wait_for_element(selector)
            end
            
            return {
                html = splash:html(),
                url = splash:url(),
            }
        end
        """
        
        # 创建Splash请求
        return SplashRequest(
            url=url,
            callback=self._parse_js_content,
            endpoint='execute',
            args={
                'lua_source': lua_script,
                'wait': self.splash_wait,
                'wait_elements': wait_elements,
                'ua': self.settings.get('USER_AGENT', 'Scrapy/HybridSpider')
            },
            meta={'item': item, 'js_fields': js_fields}
        )
    
    def _parse_js_content(self, response):
        """处理JS渲染后的内容，提取动态字段"""
        item = response.meta.get('item', {})
        js_fields = response.meta.get('js_fields', [])
        
        loader = None
        
        for field, selector in js_fields:
            # 仅处理需要JS渲染的字段
            if selector.get('mode') != 'js':
                continue
            
            # 如果还没创建loader，用当前item创建一个
            if loader is None:
                loader = scrapy.loader.ItemLoader(item=item, response=response)
            
            selector_type = selector.get('type', 'css')
            selector_value = selector.get('value', '')
            
            if not selector_value:
                continue
            
            # 提取动态渲染后的内容
            if selector_type == 'css':
                loader.add_css(field, selector_value)
            elif selector_type == 'xpath':
                loader.add_xpath(field, selector_value)
            
            # 应用处理器
            processors = selector.get('processors', [])
            for processor_name in processors:
                processor_func = self.data_processors.get_processor(processor_name)
                if processor_func:
                    # 这里简化了处理流程
                    pass
        
        # 如果创建了loader，返回加载的item
        if loader:
            return loader.load_item()
        
        # 否则返回原始item
        return item
    
    def _handle_navigation(self, response, current_level=0):
        """重写导航处理以支持混合模式"""
        navigation_info = self.navigation_manager.get_level(current_level)
        
        if not navigation_info:
            return
        
        # 检查当前导航级别是否需要JS渲染
        requires_js = navigation_info.get('requires_js', False)
        
        # 如果当前级别需要JS且启用了Splash
        if requires_js and self.use_splash:
            # 使用Splash渲染当前页面，然后继续导航
            return self._render_for_navigation(response, current_level)
        
        # 默认使用基类的静态导航处理
        return super()._handle_navigation(response, current_level)
    
    def _render_for_navigation(self, response, current_level):
        """使用JS渲染后继续导航"""
        navigation_info = self.navigation_manager.get_level(current_level)
        wait_for = navigation_info.get('wait_for', '')
        
        lua_script = """
        function main(splash, args)
            splash:set_user_agent(splash.args.ua)
            splash:go(splash.args.url)
            splash:wait(splash.args.wait)
            
            if args.wait_for and args.wait_for ~= "" then
                splash:wait_for_element(args.wait_for)
            end
            
            return {
                html = splash:html(),
                url = splash:url(),
            }
        end
        """
        
        return SplashRequest(
            url=response.url,
            callback=self._continue_navigation_after_render,
            endpoint='execute',
            args={
                'lua_source': lua_script,
                'wait': self.splash_wait,
                'wait_for': wait_for,
                'ua': self.settings.get('USER_AGENT', 'Scrapy/HybridSpider')
            },
            meta={'navigation_level': current_level}
        )
    
    def _continue_navigation_after_render(self, response):
        """JS渲染后继续导航"""
        current_level = response.meta.get('navigation_level', 0)
        
        # 使用基类的导航处理逻辑
        return super()._handle_navigation(response, current_level)
