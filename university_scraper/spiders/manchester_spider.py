# university_scraper/spiders/manchester_spider.py - Updated version
# Adding course URL information to the collected data and excluding specific components

import re  # 确保在文件顶部导入re模块
import scrapy
import copy
from scrapy.loader import ItemLoader
from scrapy.http import HtmlResponse  # 添加HtmlResponse导入
from ..items import CourseItem
from .base_spider import BaseSpider
from w3lib.html import remove_tags


class ManchesterSpider(BaseSpider):
    """
    曼彻斯特大学爬虫 - 修复版
    """
    name = 'manchester'
    allowed_domains = ['manchester.ac.uk']

    def __init__(self, year=None, *args, **kwargs):
        super(ManchesterSpider, self).__init__(*args, **kwargs)
        # 支持通过命令行参数覆盖配置中的年份
        if year:
            self.year = year
        else:
            self.year = self.config.get('settings', {}).get('year', '2025')

        self.base_url = f"https://www.manchester.ac.uk/study/undergraduate/courses/{self.year}/"
        self.start_urls = [f"{self.base_url}xml/"]

        # 课程数据收集
        self.collected_courses = {}

        # 各个部分的URL后缀
        self.sections = [
            {"name": "main", "suffix": ""},
            {"name": "entry_requirements", "suffix": "entry-requirements/"},
            {"name": "fees", "suffix": "fees-and-funding/"},
            {"name": "course_details", "suffix": "course-details/"},
            {"name": "careers", "suffix": "careers/"}
        ]

        self.logger.info(f"Manchester spider initialized with year: {self.year}")

    def start_requests(self):
        """直接处理XML列表页面，跳过默认的初始化流程"""
        for url in self.start_urls:
            yield scrapy.Request(url=url, callback=self.parse_course_list)

    def parse_course_list(self, response):
        """解析课程列表XML页面"""
        self.logger.info(f"解析课程列表页面: {response.url}")

        # 提取所有课程项
        course_items = response.xpath('//li[starts-with(@id, "id")]')
        self.logger.info(f"找到 {len(course_items)} 个课程项")

        for item in course_items:
            # 提取课程ID (移除'id'前缀)
            course_id = item.xpath('@id').get('').replace('id', '')

            # 提取课程信息
            course = {}
            course['course_name'] = item.xpath('.//div[@class="title"]/a/text()').get('').strip()
            course['degree'] = item.xpath('.//div[@class="degree"]/text()').get('').strip()
            course['duration'] = item.xpath('.//div[@class="duration"]/text()').get('').strip()
            course['ucas'] = item.xpath('.//div[@class="ucas"]/text()').get('').strip()

            # 初始化记录
            self.collected_courses[course_id] = {
                'basic_info': course,
                'processed_sections': set()
            }

            # 获取课程页面链接
            course_slug = item.xpath('.//div[@class="title"]/a/@href').get('')
            if course_slug:
                # 移除开头和结尾的斜杠
                course_slug = course_slug.strip('/')

                # 构造并保存课程主页URL
                main_url = f"{self.base_url}{course_slug}/"
                self.collected_courses[course_id]['main_url'] = main_url

                # 为每个部分创建请求
                for section in self.sections:
                    section_url = f"{self.base_url}{course_slug}/{section['suffix']}#content-main"

                    yield scrapy.Request(
                        url=section_url,
                        callback=self.parse_course_section,
                        meta={
                            'course_id': course_id,
                            'section_name': section['name']
                        }
                    )
            else:
                self.logger.warning(f"未找到课程链接: {course_id} - {course['course_name']}")

    def _filter_text_nodes(self, response, xpath_selector):
        """
        过滤掉特定的文本节点，保留正常的HTML元素内容

        Args:
            response (Response): Scrapy response对象
            xpath_selector (str): 要过滤的XPath选择器

        Returns:
            Response: 过滤后的response对象
        """
        # 获取原始HTML
        html = response.body.decode(response.encoding or 'utf-8')

        # 找到所有匹配的文本节点
        text_nodes = response.xpath(xpath_selector).getall()

        # 移除这些文本节点
        for node in text_nodes:
            if "\"They loved me because" in node or "graduates talk employability" in node:
                html = html.replace(node, '')

        # 创建一个新的响应对象
        filtered_response = HtmlResponse(
            url=response.url,
            body=html.encode(response.encoding or 'utf-8'),
            encoding=response.encoding,
            request=response.request
        )

        return filtered_response

    def _remove_excluded_components(self, response):
        """
        移除指定的组件，创建不包含这些组件的新响应对象
        使用更通用的选择器处理各种引用/对话容器

        Args:
            response (Response): 原始响应对象

        Returns:
            Response: 排除指定组件后的响应对象
        """
        # 获取原始HTML
        html = response.body.decode(response.encoding or 'utf-8')

        # 要排除的组件选择器 - 使用更通用的方式匹配各类引用容器
        excluded_selectors = [
            # 视频描述容器
            '#videoPlaylistCourseDescription1MediaContainer > div.video-description',

            # 引用容器 - 使用更通用的选择器匹配所有pull-quote类型
            'div.media-container.half-width.pull-quote',

            # 备用选择器，防止页面结构变化导致匹配失败
            'div.pull-quote',
            'blockquote',
            '.testimonial-block'
        ]

        # 遍历所有要排除的选择器
        for selector in excluded_selectors:
            # 提取匹配选择器的所有元素
            elements = response.css(selector)
            for element in elements:
                # 获取元素的HTML
                element_html = element.get()
                if element_html:
                    # 从HTML中移除元素
                    html = html.replace(element_html, '')

        # 创建新的响应对象
        filtered_response = HtmlResponse(
            url=response.url,
            body=html.encode(response.encoding or 'utf-8'),
            encoding=response.encoding,
            request=response.request
        )

        return filtered_response

    def parse_course_section(self, response):
        """处理课程各部分页面"""
        course_id = response.meta.get('course_id', '')
        section_name = response.meta.get('section_name', '')

        if not course_id or course_id not in self.collected_courses:
            self.logger.error(f"找不到课程记录: {course_id}")
            return

        # 标记该部分已处理
        self.collected_courses[course_id]['processed_sections'].add(section_name)

        # 首先移除排除的组件
        filtered_response = self._remove_excluded_components(response)

        # 根据部分名称提取相应信息
        if section_name == "main":
            # 初始化main部分的数据字典
            if section_name not in self.collected_courses[course_id]:
                self.collected_courses[course_id][section_name] = {}

            # 提取课程概览 - 使用共享的extract_by_heading方法
            course_overview = self.scraping_utils.extract_by_heading(
                filtered_response,
                'Course overview',
                ['h3'],
                until_next_heading=True
            )
            if course_overview:
                self.collected_courses[course_id][section_name]['course_overview'] = course_overview

            # 提取联系方式
            contact_details = self.scraping_utils.extract_by_heading(
                filtered_response,
                'Contact details',
                ['h3'],
                until_next_heading=True
            )
            if contact_details:
                self.collected_courses[course_id][section_name]['contact_details'] = contact_details

            # 从fact-file部分提取精确的课程时长信息
            duration_element = filtered_response.css(
                '#fact-file > div.content > div.duration-entry-ucas > ul > li:nth-child(1) > span > strong')
            if duration_element:
                duration = duration_element.css('::text').get('').strip()
                if duration:
                    # 更新基本信息中的duration字段
                    self.collected_courses[course_id]['basic_info']['duration'] = duration
                    self.logger.info(f"从课程页面提取到精确的duration: {duration} (课程ID: {course_id})")

            # 尝试备用选择器，以防页面结构变化
            if not duration_element or not duration:
                # 备用选择器1
                duration_element = filtered_response.css('#fact-file .duration')
                if duration_element:
                    duration = duration_element.css('::text').get('').strip()
                    if duration:
                        self.collected_courses[course_id]['basic_info']['duration'] = duration

                # 备用选择器2
                if not duration_element or not duration:
                    duration_text = self.scraping_utils.extract_by_heading(
                        filtered_response,
                        'Duration',
                        ['h3', 'h4', 'strong'],
                        until_next_heading=True
                    )
                    if duration_text:
                        # 清理提取的文本，只保留核心时长信息
                        duration_match = re.search(r'(\d+\s+years?|\d+\s+months?|Full-time|Part-time)', duration_text)
                        if duration_match:
                            self.collected_courses[course_id]['basic_info']['duration'] = duration_match.group(1)

        elif section_name == "fees":
            # 提取费用信息（只需国际学生费用）
            fee_section = self.scraping_utils.extract_by_heading(
                filtered_response,
                'Fees',
                ['h2'],
                until_next_heading=True
            )

            international_fee = None
            international_statement = None

            if fee_section:
                # 首先尝试找到包含"international"的句子
                international_sentences = re.findall(r'[^.!?]*?[Ii]nternational[^.!?]*[.!?]', fee_section)
                if international_sentences:
                    international_statement = international_sentences[0].strip()

                # 尝试从这些句子中提取具体费用
                int_fee_patterns = [
                    # 格式: international students will be £31,500
                    r'international students will be £([\d,]+)',
                    # 格式: International students: £31,500
                    r'[Ii]nternational students:?\s*£([\d,]+)',
                    # 格式: for international students is £31,500
                    r'for international students is £([\d,]+)',
                    # 格式: international fee of £31,500
                    r'international fee of £([\d,]+)',
                    # 格式: International: £31,500
                    r'[Ii]nternational:?\s*£([\d,]+)',
                    # 一般格式: 包含international和£的段落中的第一个金额
                    r'(?:[^£]*?[Ii]nternational[^£]*?)£([\d,]+)'
                ]

                # 尝试所有模式
                for pattern in int_fee_patterns:
                    int_fee_match = re.search(pattern, fee_section)
                    if int_fee_match:
                        international_fee = f"£{int_fee_match.group(1)}"
                        break

                # 如果找不到具体费用但有相关说明，使用说明
                if not international_fee and international_statement:
                    if "TBC" in international_statement or "to be confirmed" in international_statement.lower():
                        self.logger.info(f"国际学生费用待定 (课程ID: {course_id}): {international_statement}")
                        international_fee = international_statement
                    else:
                        self.logger.warning(
                            f"国际学生费用说明但无具体金额 (课程ID: {course_id}): {international_statement}")
                        international_fee = international_statement
                elif not international_fee:
                    self.logger.warning(f"无法从费用部分提取国际学生费用信息: {course_id}")

            self.collected_courses[course_id][section_name] = {
                'international_fees': international_fee
            }

        elif section_name == "course_details":
            # 提取课程描述
            description = self.scraping_utils.extract_by_heading(
                filtered_response,
                'Course description',
                ['h2'],
                until_next_heading=True
            )

            self.collected_courses[course_id][section_name] = {
                'course_description': description
            }

        elif section_name == "careers":
            # 对careers页面特殊处理，过滤文本节点
            problematic_xpath = "//div[contains(@class, 'content-main')]//div//text()"
            career_response = self._filter_text_nodes(filtered_response, problematic_xpath)

            # 使用过滤后的响应提取职业机会内容
            careers = self.scraping_utils.extract_by_heading(
                career_response,
                'Career opportunities',
                ['h2'],
                until_next_heading=True
            )

            # 额外的安全检查：如果仍有特定内容，进行正则表达式过滤
            if careers:
                # 移除特定的引号模式
                careers = re.sub(r'.*?\"They loved me because.*?[Mm]anchester.*?\"', '', careers)
                # 移除冒号开头的引号内容
                careers = re.sub(r':\s*\".*?\"', '', careers)
                # 移除视频相关内容
                careers = re.sub(r'Loading.*?watch this video\.', '', careers, flags=re.DOTALL)
                # 规范化空白字符
                careers = re.sub(r'\s+', ' ', careers).strip()

            self.collected_courses[course_id][section_name] = {
                'career_opportunities': careers
            }

        elif section_name == "entry_requirements":
            # 提取国际文凭要求
            ib = self.scraping_utils.extract_by_heading(
                filtered_response,
                'International Baccalaureate',
                ['h2'],
                until_next_heading=True
            )

            # 提取英语语言要求
            english = self.scraping_utils.extract_by_heading(
                filtered_response,
                'English language',
                ['h2'],
                until_next_heading=True
            )

            self.collected_courses[course_id][section_name] = {
                'international_baccalaureate': ib,
                'english_language': english
            }

        # 检查是否所有部分都已处理
        if len(self.collected_courses[course_id]['processed_sections']) == len(self.sections):
            return self._create_course_item(course_id)

    def _create_course_item(self, course_id):
        """创建最终的课程项"""
        course_data = self.collected_courses[course_id]

        # 创建一个字典来存储所有数据
        item_dict = {}

        # 添加基本信息
        for field, value in course_data['basic_info'].items():
            item_dict[field] = value

        # 添加各部分信息
        for section_name in [s['name'] for s in self.sections]:
            if section_name in course_data and section_name != 'processed_sections':
                for field, value in course_data[section_name].items():
                    if value:  # 只添加非空值
                        item_dict[field] = value

        # 添加大学名称
        item_dict['university'] = 'University of Manchester'

        # 添加课程URL
        if 'main_url' in course_data:
            item_dict['url'] = course_data['main_url']

        # 清理收集的数据以释放内存
        del self.collected_courses[course_id]

        return item_dict

    def closed(self, reason):
        """爬虫关闭时的清理工作"""
        # 检查是否有未完成的课程
        incomplete_courses = [
            course_id for course_id, data in self.collected_courses.items()
            if len(data['processed_sections']) < len(self.sections)
        ]

        if incomplete_courses:
            self.logger.warning(f"有 {len(incomplete_courses)} 个课程未完成所有部分的爬取")