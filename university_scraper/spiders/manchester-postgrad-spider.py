# university_scraper/spiders/manchester_postgrad_spider.py
import re
import scrapy
from scrapy.loader import ItemLoader
from scrapy.http import HtmlResponse
from ..items import CourseItem
from .base_spider import BaseSpider
from w3lib.html import remove_tags


class ManchesterPostgradSpider(BaseSpider):
    """
    曼彻斯特大学研究生课程爬虫
    """
    name = 'manchester_postgrad'
    allowed_domains = ['manchester.ac.uk', 'alliancembs.manchester.ac.uk']

    def __init__(self, year=None, *args, **kwargs):
        super(ManchesterPostgradSpider, self).__init__(*args, **kwargs)
        # 支持通过命令行参数覆盖配置中的年份
        if year:
            self.year = year
        else:
            self.year = self.config.get('settings', {}).get('year', '2025')

        self.base_url = "https://www.manchester.ac.uk/study/masters/courses/list/"
        self.start_urls = [f"{self.base_url}xml/"]

        # 课程数据收集
        self.collected_courses = {}

        # 各个部分的URL后缀
        self.sections = [
            {"name": "main", "suffix": ""},
            {"name": "application", "suffix": "application-and-selection/"},
            {"name": "course_details", "suffix": "course-details/"},
            {"name": "careers", "suffix": "careers/"}
        ]

        # 全局数据URL
        self.global_data_urls = {
            "intl_entry_requirements": "https://www.alliancembs.manchester.ac.uk/study/masters/masters-entry-requirements/international-entry-requirements/",
            "english_requirements": "https://www.alliancembs.manchester.ac.uk/study/masters/masters-entry-requirements/"
        }

        self.logger.info(f"Manchester postgraduate spider initialized")

    def start_requests(self):
        """直接处理XML列表页面，跳过默认的初始化流程"""
        # 首先获取全局数据
        for name, url in self.global_data_urls.items():
            yield scrapy.Request(
                url=url,
                callback=self.parse_global_data,
                meta={'data_type': name}
            )

        # 然后获取课程列表
        yield scrapy.Request(
            url=self.start_urls[0],
            callback=self.parse_course_list
        )

    def parse_global_data(self, response):
        """解析全局数据页面"""
        data_type = response.meta.get('data_type')
        self.logger.info(f"解析全局数据页面: {data_type} - {response.url}")

        if data_type == "intl_entry_requirements":
            # 提取中国学生入学要求
            china_requirements = self.scraping_utils.extract_by_heading(
                response,
                'China',
                ['h2'],
                until_next_heading=True
            )
            if china_requirements:
                self.global_data_manager.store_global_data('china_entry_requirements', china_requirements)
                self.logger.info(f"提取中国入学要求: {china_requirements[:100]}...")

        elif data_type == "english_requirements":
            # 提取英语语言要求
            english_requirements = self.scraping_utils.extract_by_heading(
                response,
                'English language',
                ['h3'],
                until_next_heading=True
            )
            if english_requirements:
                self.global_data_manager.store_global_data('english_requirements', english_requirements)
                self.logger.info(f"提取英语语言要求: {english_requirements[:100]}...")

    def parse_course_list(self, response):
        """解析课程列表XML页面"""
        self.logger.info(f"解析课程列表页面: {response.url}")

        # 提取所有课程项
        course_items = response.css('ul.course-list.postgraduate > li[id^="id"]')
        self.logger.info(f"找到 {len(course_items)} 个研究生课程项")

        for item in course_items:
            # 提取课程ID (移除'id'前缀)
            course_id = item.css('::attr(id)').get('').replace('id', '')

            # 提取课程信息
            course = {}
            course['course_name'] = item.css('div.title > a::text').get('').strip()
            course['degree'] = item.css('div.degree::text').get('').strip()
            course['duration'] = item.css('div.duration::text').get('').strip()

            # 初始化记录
            self.collected_courses[course_id] = {
                'basic_info': course,
                'processed_sections': set()
            }

            # 获取课程页面链接
            course_slug = item.css('div.title > a::attr(href)').get('')
            if course_slug:
                # 构造并保存课程主页URL
                main_url = f"{self.base_url}{course_slug}"
                self.collected_courses[course_id]['main_url'] = main_url

                # 为每个部分创建请求
                for section in self.sections:
                    section_url = f"{self.base_url}{course_slug}{section['suffix']}#course-profile"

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

    def _extract_table_data(self, response, table_selector):
        """
        提取表格数据并格式化，改进版能够处理复杂结构

        Args:
            response (Response): Scrapy响应对象
            table_selector (str): 表格的CSS选择器

        Returns:
            list/dict: 表格数据，根据结构返回列表或字典
        """
        table = response.css(table_selector)
        if not table:
            return None

        # 首先检查表格类型（是横向表格还是纵向表格）
        # 横向表格：第一行是标题，每行代表一个记录
        # 纵向表格：第一列是标题，每列代表一个记录

        # 获取所有行
        rows = table.css('tr')
        if not rows:
            return None

        # 检查第一行的单元格数量
        first_row_cells = rows[0].css('th, td')
        # 检查是否有明显的行标题列(第一列都是th)
        has_row_headers = all(row.css('th:first-child').get() is not None for row in rows[1:]) if len(
            rows) > 1 else False

        # 确定表格类型
        if has_row_headers or len(first_row_cells) <= 2:  # 如果有行标题或列数很少，可能是纵向表格
            # 纵向表格处理
            return self._extract_vertical_table(table)
        else:
            # 横向表格处理
            return self._extract_horizontal_table(table)
    # 在ManchesterPostgradSpider类中添加这两个缺失的方法

    def _extract_horizontal_table(self, table):
        """处理横向表格（第一行是标题，每行是一个记录）"""
        rows = table.css('tr')
        if not rows:
            return []

        # 提取表头
        headers = []
        header_cells = rows[0].css('th, td')
        for cell in header_cells:
            # 提取文本，包括子元素
            cell_text = ' '.join(cell.css('*::text').getall() or [cell.css('::text').get() or '']).strip()
            headers.append(cell_text)

        # 如果没有找到有效的表头，尝试使用第一行作为表头
        if not any(headers):
            headers = [f"Column_{i + 1}" for i in range(len(header_cells))]

        # 提取数据行
        result = []
        for row in rows[1:]:  # 跳过表头行
            cells = row.css('td, th')
            row_data = {}

            for i, cell in enumerate(cells):
                if i >= len(headers):
                    # 处理表头不足的情况
                    header_name = f"Column_{i + 1}"
                else:
                    header_name = headers[i]

                # 提取单元格文本，包括所有子元素
                cell_text = ' '.join(cell.css('*::text').getall() or [cell.css('::text').get() or '']).strip()

                # 在结果字典中存储数据
                if header_name in row_data:
                    # 如果已存在同名键，附加到现有值
                    row_data[header_name] = f"{row_data[header_name]}; {cell_text}"
                else:
                    row_data[header_name] = cell_text

            if row_data:  # 只添加非空行
                result.append(row_data)

        return result

    def _extract_vertical_table(self, table):
        """处理纵向表格（第一列是标题，每列是一个记录）"""
        rows = table.css('tr')
        if not rows:
            return {}

        # 确定是否有列标题行
        has_column_headers = len(rows[0].css('th')) > 0 if rows else False

        # 构建结果字典
        result = {}

        # 如果有列标题，处理列标题
        column_headers = []
        start_row_idx = 0

        if has_column_headers:
            # 提取列标题
            header_cells = rows[0].css('th, td')
            for i, cell in enumerate(header_cells):
                if i == 0:  # 跳过左上角单元格
                    continue
                # 提取文本
                cell_text = ' '.join(cell.css('*::text').getall() or [cell.css('::text').get() or '']).strip()
                column_headers.append(cell_text or f"Column_{i}")

            start_row_idx = 1  # 从第二行开始处理数据

        # 处理每一行（每行代表一个字段）
        for row_idx, row in enumerate(rows[start_row_idx:], start_row_idx):
            cells = row.css('th, td')
            if not cells:
                continue

            # 获取行标题（第一个单元格）
            row_header_cell = cells[0]
            row_header = ' '.join(
                row_header_cell.css('*::text').getall() or [row_header_cell.css('::text').get() or '']).strip()

            if not row_header:  # 跳过没有行标题的行
                row_header = f"Row_{row_idx + 1}"  # 使用行号作为标题

            # 如果是纵向表格但没有列标题，创建一个记录项
            if not has_column_headers or not column_headers:
                # 提取除行标题外的所有单元格
                values = []
                for cell in cells[1:]:
                    cell_text = ' '.join(cell.css('*::text').getall() or [cell.css('::text').get() or '']).strip()
                    values.append(cell_text)

                # 合并成单个值或使用列表
                if len(values) == 1:
                    result[row_header] = values[0]
                else:
                    result[row_header] = values
            else:
                # 有列标题的情况，创建行标题的嵌套字典
                row_data = {}

                for i, cell in enumerate(cells[1:], 1):  # 跳过行标题
                    if i - 1 < len(column_headers):
                        column_header = column_headers[i - 1]
                    else:
                        column_header = f"Column_{i}"

                    cell_text = ' '.join(cell.css('*::text').getall() or [cell.css('::text').get() or '']).strip()
                    row_data[column_header] = cell_text

                result[row_header] = row_data

        return result


    def _parse_fees_section(self, response):
        """解析费用部分，提取国际学生费用"""
        # 从费用部分提取信息
        fees_text = self.scraping_utils.extract_by_heading(
            response,
            'Fees',
            ['h2', 'h3'],
            until_next_heading=True
        )

        international_fee = None
        international_statement = None

        if fees_text:
            # 首先尝试找到包含"international"的句子
            international_sentences = re.findall(r'[^.!?]*?[Ii]nternational[^.!?]*[.!?]', fees_text)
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
                int_fee_match = re.search(pattern, fees_text)
                if int_fee_match:
                    international_fee = f"£{int_fee_match.group(1)}"
                    break

            # 如果找不到具体费用但有相关说明，使用说明
            if not international_fee and international_statement:
                if "TBC" in international_statement or "to be confirmed" in international_statement.lower():
                    international_fee = international_statement
                else:
                    international_fee = international_statement

        return international_fee

    def _filter_text_nodes(self, response, xpath_selector):
        """
        过滤掉特定的文本节点，保留正常的HTML元素内容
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

    def parse_course_section(self, response):
        """处理课程各部分页面"""
        course_id = response.meta.get('course_id', '')
        section_name = response.meta.get('section_name', '')

        if not course_id or course_id not in self.collected_courses:
            self.logger.error(f"找不到课程记录: {course_id}")
            return

        # 标记该部分已处理
        self.collected_courses[course_id]['processed_sections'].add(section_name)

        # 根据部分名称提取相应信息
        if section_name == "main":
            # 主页面提取
            section_data = {}

            # 课程概述
            course_overview = self.scraping_utils.extract_by_heading(
                response,
                'Course overview',
                ['h2', 'h3'],
                until_next_heading=True
            )
            if course_overview:
                section_data['course_overview'] = course_overview

            # 课程选项
            course_options = self.scraping_utils.extract_by_heading(
                response,
                'Course options',
                ['h2', 'h3'],
                until_next_heading=True
            )
            if course_options:
                section_data['course_options'] = course_options

            # 开放日
            open_days = self.scraping_utils.extract_by_heading(
                response,
                'Open days',
                ['h2', 'h3'],
                until_next_heading=True
            )
            if open_days:
                section_data['open_days'] = open_days

            # 费用信息 - 特殊处理
            international_fee = self._parse_fees_section(response)
            if international_fee:
                section_data['international_fees'] = international_fee

            # 联系方式
            contact_details = self.scraping_utils.extract_by_heading(
                response,
                'Contact details',
                ['h2', 'h3'],
                until_next_heading=True
            )
            if contact_details:
                section_data['contact_details'] = contact_details

            # 课程资料表格 - 特殊处理
            course_profile_table = response.css('#course-profile > div.course-profile-content > table')
            if course_profile_table:
                table_data = self._extract_table_data(response, '#course-profile > div.course-profile-content > table')
                if table_data:
                    section_data['course_profile_table'] = table_data

            self.collected_courses[course_id][section_name] = section_data

        elif section_name == "application":
            # 申请与选拔页面提取
            section_data = {}

            # 如何申请
            how_to_apply = self.scraping_utils.extract_by_heading(
                response,
                'How to apply',
                ['h2', 'h3'],
                until_next_heading=True
            )
            if how_to_apply:
                section_data['how_to_apply'] = how_to_apply

            # 申请考虑因素
            application_consideration = self.scraping_utils.extract_by_heading(
                response,
                'Application consideration',
                ['h2', 'h3'],
                until_next_heading=True
            )
            if application_consideration:
                section_data['application_consideration'] = application_consideration

            # 延期申请
            deferrals = self.scraping_utils.extract_by_heading(
                response,
                'Deferrals',
                ['h2', 'h3'],
                until_next_heading=True
            )
            if deferrals:
                section_data['deferrals'] = deferrals

            # 重复申请
            reapplications = self.scraping_utils.extract_by_heading(
                response,
                'Re-applications',
                ['h2', 'h3'],
                until_next_heading=True
            )
            if reapplications:
                section_data['reapplications'] = reapplications

            self.collected_courses[course_id][section_name] = section_data

        elif section_name == "course_details":
            # 课程详情页面提取
            section_data = {}

            # 课程描述
            course_description = self.scraping_utils.extract_by_heading(
                response,
                'Course description',
                ['h2', 'h3'],
                until_next_heading=True
            )
            if course_description:
                section_data['course_description'] = course_description

            # 特色
            special_features = self.scraping_utils.extract_by_heading(
                response,
                'Special features',
                ['h2', 'h3'],
                until_next_heading=True
            )
            if special_features:
                section_data['special_features'] = special_features

            # 课程作业和评估
            coursework = self.scraping_utils.extract_by_heading(
                response,
                'Coursework and assessment',
                ['h2', 'h3'],
                until_next_heading=True
            )
            if coursework:
                section_data['coursework_and_assessment'] = coursework

            # 课程单元详情
            course_units = self.scraping_utils.extract_by_heading(
                response,
                'Course unit details',
                ['h2', 'h3'],
                until_next_heading=True
            )
            if course_units:
                section_data['course_unit_details'] = course_units

            self.collected_courses[course_id][section_name] = section_data

        elif section_name == "careers":
            # 对careers页面特殊处理，过滤文本节点
            problematic_xpath = "//div[contains(@class, 'content-main')]//div//text()"
            filtered_response = self._filter_text_nodes(response, problematic_xpath)

            # 职业机会
            career_opportunities = self.scraping_utils.extract_by_heading(
                filtered_response,
                'Career opportunities',
                ['h2', 'h3'],
                until_next_heading=True
            )

            # 额外的安全检查：如果仍有特定内容，进行正则表达式过滤
            if career_opportunities:
                # 移除特定的引号模式
                career_opportunities = re.sub(r'.*?\"They loved me because.*?[Mm]anchester.*?\"', '',
                                              career_opportunities)
                # 移除冒号开头的引号内容
                career_opportunities = re.sub(r':\s*\".*?\"', '', career_opportunities)
                # 移除视频相关内容
                career_opportunities = re.sub(r'Loading.*?watch this video\.', '', career_opportunities,
                                              flags=re.DOTALL)
                # 规范化空白字符
                career_opportunities = re.sub(r'\s+', ' ', career_opportunities).strip()

                self.collected_courses[course_id][section_name] = {
                    'career_opportunities': career_opportunities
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

        # 添加类型标记
        item_dict['course_type'] = 'postgraduate'

        # 添加全局数据
        global_fields = {
            'china_entry_requirements': 'china_entry_requirements',
            'english_requirements': 'english_requirements'
        }

        for global_field, item_field in global_fields.items():
            global_value = self.global_data_manager.get_global_data(global_field)
            if global_value:
                item_dict[item_field] = global_value

        # 清理收集的数据以释放内存
        del self.collected_courses[course_id]

        return item_dict

    # 在ManchesterPostgradSpider类中修改closed方法

    def closed(self, reason):
        """爬虫关闭时的清理工作和详细日志记录"""
        # 检查是否有未完成的课程
        incomplete_courses = [
            course_id for course_id, data in self.collected_courses.items()
            if len(data['processed_sections']) < len(self.sections)
        ]

        if incomplete_courses:
            self.logger.warning(f"有 {len(incomplete_courses)} 个课程未完成所有部分的爬取")

            # 记录每个未完成课程的详细信息
            self.logger.warning("未完成爬取的课程详情:")
            for course_id in incomplete_courses:
                course_data = self.collected_courses[course_id]
                course_name = course_data['basic_info'].get('course_name', 'Unknown')
                course_url = course_data.get('main_url', 'URL not available')

                # 计算哪些部分缺失
                completed_sections = course_data['processed_sections']
                all_sections = {section['name'] for section in self.sections}
                missing_sections = all_sections - completed_sections

                # 详细记录
                self.logger.warning(f"课程ID: {course_id}, 名称: {course_name}, URL: {course_url}")
                self.logger.warning(f"  已完成部分: {', '.join(completed_sections)}")
                self.logger.warning(f"  缺失部分: {', '.join(missing_sections)}")

                # 记录每个缺失部分的URL
                for section in self.sections:
                    if section['name'] not in completed_sections:
                        section_url = f"{course_url}{section['suffix']}#course-profile"
                        self.logger.warning(f"  缺失URL: {section_url}")

                # 记录已处理部分的数量
                self.logger.warning(f"  完成度: {len(completed_sections)}/{len(self.sections)} 部分")

            # 记录汇总统计
            completion_stats = {}
            for course_id in incomplete_courses:
                completed = len(self.collected_courses[course_id]['processed_sections'])
                if completed not in completion_stats:
                    completion_stats[completed] = 0
                completion_stats[completed] += 1

            for completed, count in sorted(completion_stats.items()):
                self.logger.warning(f"完成 {completed}/{len(self.sections)} 部分的课程数: {count}")