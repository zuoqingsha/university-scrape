# university_scraper/middlewares.py
import random
import logging
from scrapy import signals
from scrapy.downloadermiddlewares.retry import RetryMiddleware
from scrapy.utils.response import response_status_message


class UniversityScraperSpiderMiddleware:
    """处理爬虫特定的中间件逻辑"""
    
    @classmethod
    def from_crawler(cls, crawler):
        s = cls()
        crawler.signals.connect(s.spider_opened, signal=signals.spider_opened)
        return s
    
    def process_spider_input(self, response, spider):
        # 处理爬虫输入
        return None
    
    def process_spider_output(self, response, result, spider):
        # 处理爬虫输出
        for item in result:
            yield item
    
    def process_spider_exception(self, response, exception, spider):
        # 处理爬虫异常
        spider.logger.error(f"处理 {response.url} 时发生异常: {exception}")
        return None
    
    def process_start_requests(self, start_requests, spider):
        # 处理起始请求
        for request in start_requests:
            yield request
    
    def spider_opened(self, spider):
        spider.logger.info(f"爬虫 {spider.name} 已启动")


class UniversityScraperDownloaderMiddleware:
    """处理下载器特定的中间件逻辑"""
    
    @classmethod
    def from_crawler(cls, crawler):
        s = cls()
        crawler.signals.connect(s.spider_opened, signal=signals.spider_opened)
        return s
    
    def process_request(self, request, spider):
        # 处理请求
        # 随机设置用户代理
        user_agent_list = spider.settings.get('USER_AGENT_LIST', [])
        if user_agent_list:
            user_agent = random.choice(user_agent_list)
            request.headers['User-Agent'] = user_agent
            
        return None
    
    def process_response(self, request, response, spider):
        # 处理响应
        return response
    
    def process_exception(self, request, exception, spider):
        # 处理下载异常
        spider.logger.error(f"下载 {request.url} 时发生异常: {exception}")
        return None
    
    def spider_opened(self, spider):
        spider.logger.info(f"爬虫 {spider.name} 已启动")


class CustomRetryMiddleware(RetryMiddleware):
    """自定义重试中间件，处理特定响应状态和错误"""
    
    def __init__(self, settings):
        super(CustomRetryMiddleware, self).__init__(settings)
        self.max_retry_times = settings.getint('RETRY_TIMES', 3)
        self.retry_http_codes = set(settings.getlist('RETRY_HTTP_CODES', [500, 502, 503, 504, 408, 429]))
        self.logger = logging.getLogger(__name__)
    
    def process_response(self, request, response, spider):
        if request.meta.get('dont_retry', False):
            return response
        
        # 检查响应状态码
        if response.status in self.retry_http_codes:
            reason = response_status_message(response.status)
            return self._retry(request, reason, spider) or response
        
        # 检查网站特定错误页面
        if hasattr(spider, 'is_error_page') and spider.is_error_page(response):
            reason = "检测到错误页面"
            return self._retry(request, reason, spider) or response
        
        return response
    
    def _retry(self, request, reason, spider):
        retry_times = request.meta.get('retry_times', 0) + 1
        
        if retry_times <= self.max_retry_times:
            self.logger.debug(f"重试 {request.url} (原因: {reason}), 重试次数: {retry_times}")
            
            # 增加延迟（指数退避）
            retry_delay = 2 ** (retry_times - 1)
            request.meta['retry_delay'] = retry_delay
            
            retryreq = request.copy()
            retryreq.meta['retry_times'] = retry_times
            retryreq.dont_filter = True
            
            return retryreq
        else:
            self.logger.warning(f"{request.url} 已达到最大重试次数({self.max_retry_times})")
            return None


class JavaScriptMiddleware:
    """
    处理JavaScript动态内容的中间件
    用于非Splash情况下的简单JS处理
    """
    
    @classmethod
    def from_crawler(cls, crawler):
        s = cls()
        crawler.signals.connect(s.spider_opened, signal=signals.spider_opened)
        return s
    
    def process_request(self, request, spider):
        # 检查请求是否需要JS处理
        if request.meta.get('requires_js', False) and not request.meta.get('using_splash', False):
            # 这里可以使用其他方法处理JS，例如内置的浏览器渲染
            # 注意：实际实现可能需要根据您的环境和需求调整
            self.logger.warning("JS处理请求未使用Splash，可能无法正确渲染")
        return None
    
    def spider_opened(self, spider):
        self.logger.info(f"爬虫 {spider.name} 已启动")
        self.logger = spider.logger
