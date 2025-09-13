# university_scraper/settings.py
BOT_NAME = 'university_scraper'

SPIDER_MODULES = ['university_scraper.spiders']
NEWSPIDER_MODULE = 'university_scraper.spiders'

# 遵守robots.txt规则
ROBOTSTXT_OBEY = True

# 超时设置（秒）
DOWNLOAD_TIMEOUT = 180

# 默认请求头
DEFAULT_REQUEST_HEADERS = {
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8,en-US;q=0.7',
    'Accept-Encoding': 'gzip, deflate',
}

# 启用或禁用蜘蛛中间件
SPIDER_MIDDLEWARES = {
    'university_scraper.middlewares.UniversityScraperSpiderMiddleware': 543,
}

# 启用或禁用下载中间件
DOWNLOADER_MIDDLEWARES = {
    'university_scraper.middlewares.UniversityScraperDownloaderMiddleware': 543,
    'scrapy_splash.SplashCookiesMiddleware': 723,
    'scrapy_splash.SplashMiddleware': 725,
    'scrapy.downloadermiddlewares.httpcompression.HttpCompressionMiddleware': 810,
}

# 启用或禁用扩展
EXTENSIONS = {
    'scrapy.extensions.telnet.TelnetConsole': None,
}

# 启用和配置AutoThrottle扩展（默认禁用）
AUTOTHROTTLE_ENABLED = True
# 初始下载延迟
AUTOTHROTTLE_START_DELAY = 5
# 最大下载延迟
AUTOTHROTTLE_MAX_DELAY = 60
# 平均并发请求数
AUTOTHROTTLE_TARGET_CONCURRENCY = 1.0
# 显示每个接收到的响应的节流统计信息
AUTOTHROTTLE_DEBUG = False

# 并发请求数
CONCURRENT_REQUESTS = 16
# 对同一个网站的并发请求数
CONCURRENT_REQUESTS_PER_DOMAIN = 8
# 对同一个IP的并发请求数
CONCURRENT_REQUESTS_PER_IP = 0

# 下载器在下载同一个网站下一个页面前需要等待的时间（秒）
DOWNLOAD_DELAY = 1

# 配置项目管道
ITEM_PIPELINES = {
    'university_scraper.pipelines.UniversityScraperPipeline': 300,
    'university_scraper.pipelines.JsonExportPipeline': 800,
}

# Splash设置
SPLASH_URL = 'http://localhost:8050'
DUPEFILTER_CLASS = 'scrapy_splash.SplashAwareDupeFilter'
HTTPCACHE_STORAGE = 'scrapy_splash.SplashAwareFSCacheStorage'

# 缓存设置
HTTPCACHE_ENABLED = True
HTTPCACHE_EXPIRATION_SECS = 86400
HTTPCACHE_DIR = 'httpcache'
HTTPCACHE_IGNORE_HTTP_CODES = [500, 502, 503, 504, 400, 401, 403, 404, 408]

# 用户代理列表，随机选择一个
USER_AGENT_LIST = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:89.0) Gecko/20100101 Firefox/89.0',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.1 Safari/605.1.15',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36 Edg/91.0.864.59',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/92.0.4515.107 Safari/537.36'
]

# 启用随机用户代理
RANDOM_UA_PER_PROXY = True

# 数据导出设置
FEED_EXPORT_ENCODING = 'utf-8'
FEED_EXPORT_INDENT = 4

# 自定义设置
# 数据存储路径
DATA_STORE_PATH = 'data'
# 配置目录
CONFIG_PATH = 'site_configs'
# 日志级别
LOG_LEVEL = 'INFO'
# 重试次数
RETRY_TIMES = 3
# 是否启用详细日志
VERBOSE_LOGGING = False


# Excel导出设置
ENABLE_EXCEL_EXPORT = True  # 设置为False可禁用Excel导出

# 更新ITEM_PIPELINES包含Excel导出管道
ITEM_PIPELINES = {
    'university_scraper.pipelines.UniversityScraperPipeline': 300,
    'university_scraper.pipelines.JsonExportPipeline': 800,
    'university_scraper.pipelines.ExcelExportPipeline': 810,  # 添加Excel导出管道
}