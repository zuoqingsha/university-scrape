# university_scraper/spiders/form_spider.py
import json
from urllib.parse import urlencode
from scrapy_splash import SplashRequest
from .js_spider import JsSpider


class FormSpider(JsSpider):
    """
    表单交互爬虫 - 处理需要填写表单或执行复杂交互的网站
    继承自JsSpider以获取完整JS渲染支持
    """
    
    def __init__(self, *args, **kwargs):
        super(FormSpider, self).__init__(*args, **kwargs)
        # 表单配置
        self.form_config = self.config.get('form', {})
        self.form_selectors = self.form_config.get('selectors', {})
        self.form_submit = self.form_config.get('submit', {})
        self.form_method = self.form_submit.get('method', 'GET')
        self.ajax_mode = self.form_config.get('ajax_mode', False)
    
    def start_requests(self):
        """开始爬取，先获取表单页面"""
        for url in self.start_urls:
            # 获取表单页面
            yield self._create_splash_request(
                url, 
                self._parse_form_page,
                {'form_url': url}
            )
    
    def _parse_form_page(self, response):
        """解析表单页面，准备提交表单"""
        form_url = response.meta.get('form_url', response.url)
        
        # 检查是否需要从页面提取表单参数
        extract_params = self.form_config.get('extract_params', [])
        extracted_values = {}
        
        for param in extract_params:
            name = param.get('name')
            selector = param.get('selector', {})
            selector_type = selector.get('type', 'css')
            selector_value = selector.get('value', '')
            
            if not name or not selector_value:
                continue
                
            # 提取参数值
            if selector_type == 'css':
                values = response.css(selector_value).getall()
            else:  # xpath
                values = response.xpath(selector_value).getall()
                
            if values:
                extracted_values[name] = values[0]
        
        # 从配置获取固定参数
        fixed_params = self.form_config.get('fixed_params', {})
        
        # 合并参数（提取的参数优先）
        form_params = {**fixed_params, **extracted_values}
        
        # 执行表单提交
        return self._submit_form(form_url, form_params, response)
    
    def _submit_form(self, form_url, form_params, response):
        """提交表单获取数据"""
        if self.ajax_mode:
            # AJAX模式：使用Splash执行XHR请求
            return self._submit_form_ajax(form_url, form_params, response)
        elif self.form_method == 'POST':
            # POST表单：使用Splash执行POST
            return self._submit_form_post(form_url, form_params, response)
        else:
            # GET表单：构建URL参数
            return self._submit_form_get(form_url, form_params, response)
    
    def _submit_form_get(self, form_url, form_params, response):
        """GET方式提交表单"""
        # 构建查询字符串
        query_string = urlencode(form_params)
        full_url = f"{form_url}?{query_string}"
        
        # 使用Splash执行GET请求
        return self._create_splash_request(
            full_url, 
            self._parse_form_results
        )
    
    def _submit_form_post(self, form_url, form_params, response):
        """POST方式提交表单"""
        lua_script = """
        function main(splash, args)
            splash:init_cookies(splash.args.cookies)
            
            -- 创建表单数据
            local form_data = {}
            for key, value in pairs(args.form_params) do
                form_data[key] = value
            end
            
            -- 发送POST请求
            local response = splash:http_post{
                url = args.form_url,
                body = form_data,
                headers = {
                    ["Content-Type"] = "application/x-www-form-urlencoded",
                    ["User-Agent"] = args.ua
                }
            }
            
            if response.ok then
                splash:set_content(response.body)
                return {
                    html = splash:html(),
                    url = splash:url(),
                }
            else
                error("POST请求失败: " .. response.status)
            end
        end
        """
        
        # 获取cookies
        cookies = {}
        for cookie in response.headers.getlist('Set-Cookie'):
            # 简化的cookie处理，实际应用可能需要更复杂的解析
            parts = cookie.decode('utf-8').split(';')[0].split('=')
            if len(parts) >= 2:
                cookies[parts[0]] = parts[1]
        
        return SplashRequest(
            url=form_url,
            callback=self._parse_form_results,
            endpoint='execute',
            args={
                'lua_source': lua_script,
                'form_url': form_url,
                'form_params': form_params,
                'ua': self.settings.get('USER_AGENT', 'Scrapy/FormSpider'),
                'cookies': cookies
            }
        )
    
    def _submit_form_ajax(self, form_url, form_params, response):
        """AJAX方式提交表单"""
        # AJAX请求配置
        ajax_config = self.form_config.get('ajax', {})
        ajax_url = ajax_config.get('url', form_url)
        ajax_method = ajax_config.get('method', 'POST')
        content_type = ajax_config.get('content_type', 'application/json')
        
        lua_script = """
        function main(splash, args)
            splash:init_cookies(splash.args.cookies)
            splash:go(args.base_url)
            splash:wait(1)
            
            -- 准备AJAX请求参数
            local params = args.form_params
            local method = args.ajax_method
            local ajax_url = args.ajax_url
            local headers = {
                ["Content-Type"] = args.content_type,
                ["User-Agent"] = args.ua,
                ["X-Requested-With"] = "XMLHttpRequest"
            }
            
            -- 序列化参数
            local body
            if args.content_type == "application/json" then
                body = splash:jsfunc("JSON.stringify")(params)
            else
                -- 构建表单数据
                body = ""
                for key, value in pairs(params) do
                    if body ~= "" then body = body .. "&" end
                    body = body .. key .. "=" .. splash:jsfunc("encodeURIComponent")(value)
                end
            end
            
            -- 执行AJAX请求
            local xhr = splash:jsfunc([[
                function(method, url, body, headers) {
                    var xhr = new XMLHttpRequest();
                    xhr.open(method, url, false);
                    
                    for (var key in headers) {
                        xhr.setRequestHeader(key, headers[key]);
                    }
                    
                    xhr.send(body);
                    
                    return {
                        status: xhr.status,
                        responseText: xhr.responseText
                    };
                }
            ]])
            
            local result = xhr(method, ajax_url, body, headers)
            
            return {
                html = result.responseText,
                url = ajax_url,
                status = result.status
            }
        end
        """
        
        # 获取cookies
        cookies = {}
        for cookie in response.headers.getlist('Set-Cookie'):
            parts = cookie.decode('utf-8').split(';')[0].split('=')
            if len(parts) >= 2:
                cookies[parts[0]] = parts[1]
        
        return SplashRequest(
            url=form_url,  # 基础URL，用于初始化Splash
            callback=self._parse_ajax_results,
            endpoint='execute',
            args={
                'lua_source': lua_script,
                'base_url': form_url,
                'ajax_url': ajax_url,
                'ajax_method': ajax_method,
                'content_type': content_type,
                'form_params': form_params,
                'ua': self.settings.get('USER_AGENT', 'Scrapy/FormSpider'),
                'cookies': cookies
            }
        )
    
    def _parse_form_results(self, response):
        """处理表单提交结果"""
        # 检查是否需要进一步交互
        if self.form_config.get('has_pagination', False):
            # 处理分页
            return self._handle_form_pagination(response)
        
        # 检查结果是否为列表页或详情页
        result_type = self.form_config.get('result_type', 'list')
        
        if result_type == 'list':
            # 处理结果列表
            return self._parse_result_list(response)
        else:
            # 直接解析详情页
            return self._parse_target_page(response)
    
    def _parse_ajax_results(self, response):
        """处理AJAX请求结果"""
        # AJAX返回通常是JSON
        try:
            result = json.loads(response.text)
            
            # 创建一个包含AJAX结果的项目
            ajax_data = {'ajax_response': result}
            
            # 检查结果格式并处理
            # 这里需要根据实际AJAX响应结构定制处理逻辑
            
            return ajax_data
        except json.JSONDecodeError:
            self.logger.error("AJAX响应不是有效的JSON")
            return None
    
    def _handle_form_pagination(self, response):
        """处理表单分页"""
        # 获取分页配置
        pagination = self.form_config.get('pagination', {})
        next_page_selector = pagination.get('next_page_selector', {})
        
        selector_type = next_page_selector.get('type', 'css')
        selector_value = next_page_selector.get('value', '')
        
        if not selector_value:
            return self._parse_result_list(response)
        
        # 提取下一页链接
        next_page = None
        if selector_type == 'css':
            next_page = response.css(selector_value).get()
        elif selector_type == 'xpath':
            next_page = response.xpath(selector_value).get()
        
        # 处理当前页结果
        results = list(self._parse_result_list(response))
        
        # 如果有下一页，继续爬取
        if next_page:
            # 构建下一页请求
            next_request = self._create_splash_request(
                next_page,
                self._handle_form_pagination
            )
            results.append(next_request)
        
        return results
    
    def _parse_result_list(self, response):
        """解析结果列表，提取详情页链接"""
        # 获取列表页配置
        list_config = self.form_config.get('result_list', {})
        item_selector = list_config.get('item_selector', {})
        link_selector = list_config.get('link_selector', {})
        
        # 获取项目选择器
        item_selector_type = item_selector.get('type', 'css')
        item_selector_value = item_selector.get('value', '')
        
        if not item_selector_value:
            self.logger.error("未配置结果列表选择器")
            return
        
        # 选择所有项目
        items = []
        if item_selector_type == 'css':
            items = response.css(item_selector_value)
        elif item_selector_type == 'xpath':
            items = response.xpath(item_selector_value)
        
        # 从每个项目提取详情链接
        link_selector_type = link_selector.get('type', 'css')
        link_selector_value = link_selector.get('value', '')
        
        for item in items:
            # 提取链接
            link = None
            if link_selector_type == 'css':
                link = item.css(link_selector_value).get()
            elif link_selector_type == 'xpath':
                link = item.xpath(link_selector_value).get()
            
            if link:
                # 创建详情页请求
                yield response.follow(
                    link,
                    callback=self._parse_target_page
                )
