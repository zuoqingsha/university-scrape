# university_scraper/spiders/js_spider.py
from scrapy_splash import SplashRequest
from .base_spider import BaseSpider


class JsSpider(BaseSpider):
    """
    JavaScript爬虫 - 处理主要内容需要JS渲染的网站
    所有页面都使用浏览器渲染
    """
    
    def __init__(self, *args, **kwargs):
        super(JsSpider, self).__init__(*args, **kwargs)
        # JS设置
        self.splash_wait = self.config.get('settings', {}).get('splash_wait', 3)
        self.wait_for_selectors = self.config.get('settings', {}).get('wait_for_selectors', [])
    
    def start_requests(self):
        """所有请求都使用Splash渲染"""
        for url in self.start_urls:
            yield self._create_splash_request(url, self.parse)
    
    def _create_splash_request(self, url, callback, meta=None):
        """创建Splash请求"""
        if meta is None:
            meta = {}
            
        lua_script = """
        function main(splash, args)
            splash:set_user_agent(splash.args.ua)
            
            splash:go(splash.args.url)
            splash:wait(splash.args.wait)
            
            -- 等待特定元素加载
            for _, selector in ipairs(splash.args.wait_for or {}) do
                splash:wait_for_element(selector)
            end
            
            -- 可选：执行自定义JS
            if args.custom_js and args.custom_js ~= "" then
                splash:runjs(args.custom_js)
                splash:wait(0.5)  -- 等待JS执行
            end
            
            return {
                html = splash:html(),
                url = splash:url(),
                png = splash:png(),  -- 可选，用于调试
                har = splash:har(),   -- 可选，用于调试
            }
        end
        """
        
        # 自定义JS（如果配置中有）
        custom_js = self.config.get('settings', {}).get('custom_js', '')
        
        return SplashRequest(
            url=url,
            callback=callback,
            endpoint='execute',
            args={
                'lua_source': lua_script,
                'wait': self.splash_wait,
                'wait_for': self.wait_for_selectors,
                'ua': self.settings.get('USER_AGENT', 'Scrapy/JsSpider'),
                'custom_js': custom_js
            },
            meta=meta,
            # 可选：设置缓存策略
            cache_args=['lua_source']
        )
    
    def _continue_navigation(self, response):
        """重写导航继续方法，确保使用Splash渲染"""
        current_level = response.meta.get('navigation_level', 0)
        navigation_info = self.navigation_manager.get_level(current_level)
        
        if not navigation_info:
            return
        
        # 检查是否是目标级别
        if navigation_info.get('is_target', False):
            return self._parse_target_page(response)
        
        # 提取导航链接
        links = self._extract_navigation_links(response, navigation_info)
        
        for link in links:
            meta = {
                'navigation_level': current_level + 1,
                'parent_url': response.url,
            }
            
            # 确保使用Splash渲染下一级页面
            yield self._create_splash_request(link, self._continue_navigation, meta)
    
    def _parse_target_page(self, response):
        """解析目标页面，所有内容都已通过JS渲染"""
        # 使用基类的解析逻辑，但在已渲染的页面上
        item = super()._parse_target_page(response)
        
        # 处理任何特定于JS的后处理逻辑
        # ...
        
        return item
    
    def _extract_navigation_links(self, response, navigation_info):
        """从已渲染的页面提取导航链接"""
        links = super()._extract_navigation_links(response, navigation_info)
        
        # 额外处理：某些链接可能是JS生成或需要特殊处理
        click_selector = navigation_info.get('click_selector')
        if click_selector:
            # 这里简化了，实际情况下可能需要更复杂的处理
            # 例如回到Splash执行点击操作
            pass
            
        return links
    
    def _extract_field(self, response, loader, field, selector_info):
        """从已渲染的页面提取字段"""
        # 所有内容都已渲染，无需区分静态/动态模式
        selector_type = selector_info.get('type', 'css')
        selector_value = selector_info.get('value', '')
        
        if not selector_value:
            return
        
        # 提取内容
        if selector_type == 'css':
            loader.add_css(field, selector_value)
        elif selector_type == 'xpath':
            loader.add_xpath(field, selector_value)
        else:
            self.logger.warning(f"不支持的选择器类型: {selector_type}")
        
        # 应用处理器
        processors = selector_info.get('processors', [])
        for processor_name in processors:
            processor_func = self.data_processors.get_processor(processor_name)
            if processor_func:
                # 处理逻辑
                pass
