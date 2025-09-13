# university_scraper/spiders/cambridge_spider.py - Updated version
import scrapy
from scrapy.loader import ItemLoader
from ..items import CourseItem
from .base_spider import BaseSpider
from w3lib.html import remove_tags


class CambridgeSpider(BaseSpider):
    """
    Cambridge University课程爬虫
    使用增强的BaseSpider框架
    """
    name = 'cambridge'
    allowed_domains = ['undergraduate.study.cam.ac.uk']
    start_urls = ['https://www.undergraduate.study.cam.ac.uk/courses?ucam-ref=homepage-signpost']

    def before_start_crawler(self):
        """爬虫启动前的钩子"""
        self.logger.info("Cambridge spider initialized")

    def after_external_pages(self, results):
        """外部页面处理完成的钩子"""
        self.logger.info(f"剑桥外部页面处理完成，开始主爬取")
        # 直接处理课程列表页面
        return self.create_requests(
            self.start_urls[0],
            self.parse
        )

    def create_requests(self, urls, callback, meta=None, **kwargs):
        """创建请求的辅助方法"""
        meta = meta or {}
        requests = []

        if not isinstance(urls, list):
            urls = [urls]

        for url in urls:
            if not url:
                continue

            req = scrapy.Request(
                url=url,
                callback=callback,
                meta=meta.copy(),
                **kwargs
            )
            requests.append(req)

        return requests

    def customize_navigation(self, response, level):
        """定制导航处理"""
        # 对于剑桥，直接从课程列表提取课程链接
        if level == 0 and '/courses?' in response.url:
            self.logger.info(f"解析课程列表页面: {response.url}")

            # 提取课程链接
            course_links = response.css('#block-system-main a::attr(href)').getall()

            if not course_links:
                self.logger.warning("未找到课程链接，尝试备用选择器")
                course_links = response.css('a::attr(href)').getall()
                course_links = [link for link in course_links if '/courses/' in link]

            self.logger.info(f"找到 {len(course_links)} 个课程链接")

            # 跟踪每个课程链接
            requests = []
            for link in course_links:
                self.logger.info(f"跟踪课程链接: {response.urljoin(link)}")
                requests.append(response.follow(link, callback=self.parse_course))

            return requests

        # 其他情况使用默认处理
        return None

    def parse(self, response):
        """解析课程列表页面"""
        return self.customize_navigation(response, 0)

    def parse_course(self, response):
        """解析课程页面"""
        self.logger.info(f"解析课程页面: {response.url}")
        return self._parse_target_page(response)

    def before_parse_item(self, response, loader):
        """自定义字段提取"""
        # 处理课程标题，提取课程名称和代码
        title = response.css('h1::text').get()
        if title:
            # Cambridge学位格式通常为 "课程名称 (学位代码)"
            if '(' in title and ')' in title:
                course_name = title.split('(')[0].strip()
                course_code = title.split('(')[1].split(')')[0].strip()
                loader.add_value('course_name', course_name)
                loader.add_value('course_code', course_code)
            else:
                # 对于没有括号的标题，整个标题作为课程名称
                loader.add_value('course_name', title)

        # 提取面包屑导航中的系部信息
        department = response.css('.breadcrumb-trail a:nth-child(2)::text').get()
        if department:
            loader.add_value('department', department.strip())

        # 提取课程大纲 - 使用基类中的extract_by_heading方法
        self.extract_by_heading(response, 'course_outline', 'Course outline', ['h2', 'h3'], True)

        # 提取关键信息部分
        key_info_selector = '#block-views-course-views-block-1 > div.campl-content-container'
        key_info = response.css(key_info_selector).get()
        if key_info:
            loader.add_value('key_information', remove_tags(key_info).strip())

        # 提取学习成果
        self.extract_by_heading(response, 'learning_outcomes', 'Learning outcomes', ['h2', 'h3'], True)

        # 提取入学要求
        self.extract_by_heading(response, 'entry_requirements', 'Entry requirements', ['h2', 'h3'], True)

    def after_parse_item(self, item):
        """解析项目后的处理"""
        # 记录提取的课程
        if 'course_name' in item:
            self.logger.info(f"提取课程: {item.get('course_name')}")

        return item