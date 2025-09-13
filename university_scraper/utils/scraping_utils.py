# university_scraper/utils/scraping_utils.py
import re
from w3lib.html import remove_tags
from scrapy.selector import SelectorList


class ScrapingUtils:
    """
    网页内容提取工具类，提供高级网页内容提取功能
    用于处理复杂的数据提取场景，如元素之间的内容、基于标题的内容提取等
    """

    def extract_between_elements(self, response, start_selector, end_selector=None,
                                 include_start=False, include_end=False):
        """
        提取两个元素之间的所有内容

        Args:
            response (Response): Scrapy response对象
            start_selector (str): 开始元素的CSS或XPath选择器
            end_selector (str, optional): 结束元素的CSS或XPath选择器，如果为None则提取到文档结束
            include_start (bool): 是否包含开始元素的内容
            include_end (bool): 是否包含结束元素的内容

        Returns:
            str: 提取的文本内容，以换行符分隔
        """
        content = []

        # 确定选择器类型和查找方法
        if start_selector.startswith('//'):
            start_element = response.xpath(start_selector)
            select_method = 'xpath'
        else:
            start_element = response.css(start_selector)
            select_method = 'css'

        if not start_element:
            return ""

        # 如果包含开始元素，添加它的文本
        if include_start:
            if select_method == 'css':
                start_text = start_element.css('::text').getall()
            else:
                start_text = start_element.xpath('.//text()').getall()

            if start_text:
                content.extend([t.strip() for t in start_text if t.strip()])

        # 获取开始元素之后的所有元素
        siblings = start_element.xpath('./following-sibling::*')

        # 如果有结束选择器，只提取到该元素为止
        if end_selector:
            end_found = False
            for sibling in siblings:
                # 检查是否是结束元素
                if end_selector.startswith('//'):
                    is_end = bool(sibling.xpath(end_selector.replace('//', '.')))
                else:
                    # 将CSS选择器转换为XPath检查
                    is_end = self._css_matches(sibling, end_selector)

                if is_end:
                    if include_end:
                        end_text = sibling.xpath('.//text()').getall()
                        if end_text:
                            content.extend([t.strip() for t in end_text if t.strip()])
                    end_found = True
                    break

                # 添加元素文本
                text = sibling.xpath('.//text()').getall()
                if text:
                    content.extend([t.strip() for t in text if t.strip()])
        else:
            # 如果没有结束选择器，提取所有后续元素
            for sibling in siblings:
                text = sibling.xpath('.//text()').getall()
                if text:
                    content.extend([t.strip() for t in text if t.strip()])

        # 合并文本并去除多余空白
        return '\n'.join(content)

    def extract_by_heading(self, response, heading_text, heading_tags=None, until_next_heading=True):
        """
        查找包含特定文本的标题，并提取其后的内容
        增强版：
        1. 过滤掉JavaScript代码、视频播放器相关内容和其他非描述性内容
        2. 保留HTML元素的结构信息，对不同元素类型进行标记
        3. 彻底清除隐藏的引号内容

        Args:
            response (Response): Scrapy response对象
            heading_text (str): 要查找的标题文本（可以是部分匹配）
            heading_tags (list, optional): 要考虑的标题标签列表，默认为['h2']
            until_next_heading (bool): 是否提取到下一个标题为止

        Returns:
            str: 提取的内容文本，经过清理和结构化
        """
        if heading_tags is None:
            heading_tags = ['h2']

        content_elements = []
        found = False

        # 首先尝试CSS选择器
        for tag in heading_tags:
            if found:
                break

            # 尝试CSS选择器 - 注意：这种方式只在某些Scrapy版本中支持，不是所有版本都支持:contains
            headings = response.css(f"{tag}:contains('{heading_text}')")
            if headings:
                found = True
                heading = headings[0]

                # 获取所有后续元素直到下一个标题
                following_elements = []
                current = heading.xpath('./following-sibling::*')

                for element in current:
                    tag_name = element.xpath('name()').get().lower()
                    if until_next_heading and tag_name in heading_tags:
                        break
                    following_elements.append((tag_name, element.get()))

                if following_elements:
                    content_elements = following_elements

            # 如果CSS未找到，尝试XPath
            if not found:
                xpath_expr = f"//{tag}[contains(text(), '{heading_text}')]"
                headings = response.xpath(xpath_expr)

                if headings:
                    found = True
                    heading = headings[0]

                    # 获取所有后续元素直到下一个标题
                    following_elements = []
                    current = heading.xpath('./following-sibling::*')

                    for element in current:
                        tag_name = element.xpath('name()').get().lower()
                        if until_next_heading and tag_name in heading_tags:
                            break
                        following_elements.append((tag_name, element.get()))

                    if following_elements:
                        content_elements = following_elements

        # 如果没有找到内容，返回空字符串
        if not content_elements:
            return ""

        # 处理提取出的元素，保留结构信息
        formatted_content = []
        for tag_name, element_html in content_elements:
            # 清理HTML标签，保留文本
            text = remove_tags(element_html).strip()

            # 如果文本为空，跳过
            if not text:
                continue

            # 过滤JavaScript和视频播放器文本
            text = self._filter_javascript(text)
            text = self._filter_video_content(text)
            text = self._filter_quoted_phrases(text)

            # 如果过滤后为空，跳过
            if not text.strip():
                continue

            # 根据HTML标签类型，添加不同的前缀或格式
            if tag_name == 'p':
                formatted_content.append(text)
            elif tag_name == 'li':
                formatted_content.append(f"• {text}")
            elif tag_name == 'ul' or tag_name == 'ol':
                # 处理列表，在Scrapy中列表项通常会单独出现，这里作为备用处理
                for line in text.split('\n'):
                    if line.strip():
                        formatted_content.append(f"• {line.strip()}")
            elif tag_name in ['h3', 'h4', 'h5', 'h6']:
                # 子标题格式
                formatted_content.append(f"\n## {text}\n")
            elif tag_name == 'div':
                # 尝试检测div是否包含列表样式内容
                if '•' in text or '-' in text or any(line.strip().startswith('•') for line in text.split('\n')):
                    # 可能是列表，按行分割并格式化
                    for line in text.split('\n'):
                        line = line.strip()
                        if line:
                            if not line.startswith('•') and not line.startswith('-'):
                                line = f"• {line}"
                            formatted_content.append(line)
                else:
                    formatted_content.append(text)
            else:
                # 其他类型的元素
                formatted_content.append(text)

        # 合并内容，保持段落结构
        joined_content = "\n\n".join(formatted_content)

        # 清理最终的空白字符
        joined_content = self._clean_whitespace(joined_content)

        return joined_content.strip()

    def _filter_javascript(self, text):
        """
        过滤JavaScript代码

        Args:
            text (str): 原始文本

        Returns:
            str: 过滤后的文本
        """
        import re
        # 移除var开头的JavaScript代码行
        text = re.sub(r'var\s+\w+\s*=.*?;', '', text)

        # 移除push、youtubeId等JavaScript相关内容
        text = re.sub(r'.*?push\s*\(.*?\).*?;', '', text)
        text = re.sub(r'.*?youtubeId.*?;', '', text)
        text = re.sub(r'.*?vpUrl.*?;', '', text)

        # 移除可能的JSON对象内容
        text = re.sub(r'\{\s*[\w"]+\s*:.*?\}', '', text)

        return text

    def _filter_video_content(self, text):
        """
        过滤视频播放器相关内容

        Args:
            text (str): 原始文本

        Returns:
            str: 过滤后的文本
        """
        import re
        # 过滤常见的视频播放器相关文本
        video_patterns = [
            r'Loading',
            r'Please enable JavaScript to watch this video\.',
            r'Unable to play video\.',
            r'Video player is loading',
            r'.*?graduates talk employability.*?',  # 视频标题模式
        ]

        for pattern in video_patterns:
            text = re.sub(pattern, '', text)

        return text

    def _filter_quoted_phrases(self, text):
        """
        过滤引号内的特定短语，特别是看不见的元数据

        Args:
            text (str): 原始文本

        Returns:
            str: 过滤后的文本
        """
        import re

        # 移除类似 ": \"They loved me because I was a Graduate from the University of Manchester\"" 的模式
        text = re.sub(r':\s*\".*?loved me because.*?[Mm]anchester.*?\"', '', text)

        # 移除任何悬空的引号开头的短语
        text = re.sub(r'^\".*?\"', '', text)

        # 移除任何冒号加引号开头的短语
        text = re.sub(r':\s*\".*?\"', '', text)

        return text

    def _clean_whitespace(self, text):
        """
        清理空行、多余空格和特殊空白字符，包括NNBSP

        Args:
            text (str): 原始文本

        Returns:
            str: 清理后的文本
        """
        import re

        if not text:
            return ""

        # 替换所有特殊空白字符为普通空格
        # 包括: non-breaking space, narrow non-breaking space,
        # em space, en space, thin space, 等各种特殊空格
        SPECIAL_SPACES = [
            '\xa0',  # non-breaking space (&nbsp;)
            '\u202F',  # narrow non-breaking space (NNBSP)
            '\u2003',  # em space
            '\u2002',  # en space
            '\u2009',  # thin space
            '\u2000',  # quarter-em space
            '\u2001',  # em quad
            '\u2004',  # three-per-em space
            '\u2005',  # four-per-em space
            '\u2006',  # six-per-em space
            '\u2007',  # figure space
            '\u2008',  # punctuation space
            '\u200A',  # hair space
            '\u205F',  # medium mathematical space
            '\u3000',  # ideographic space (CJK)
            # 零宽度空格类字符
            '\u200B',  # zero width space
            '\u200C',  # zero width non-joiner
            '\u200D',  # zero width joiner
            '\uFEFF',  # zero width no-break space (BOM)
        ]

        for space in SPECIAL_SPACES:
            text = text.replace(space, ' ')

        # 使用正则表达式替换任何其他不可见字符
        text = re.sub(r'[\u0000-\u001F\u007F-\u009F]', '', text)

        # 将多个换行符替换为单个换行符
        text = re.sub(r'\n{2,}', '\n', text)

        # 将多个空格替换为单个空格
        text = re.sub(r' {2,}', ' ', text)

        # 按行分割，仅保留非空行
        lines = []
        for line in text.split('\n'):
            line = line.strip()
            if line:
                lines.append(line)

        # 重新组合文本
        return '\n'.join(lines)
    def extract_labeled_field(self, response, field_label, container_selector=None):
        """
        在标签-值结构中查找特定标签并提取其值

        Args:
            response (Response): Scrapy response对象
            field_label (str): 字段标签文本
            container_selector (str, optional): 包含所有字段的容器选择器，默认为文档主体

        Returns:
            str: 提取的字段值
        """
        # 如果提供了容器选择器，限制在该容器内查找
        container = response
        if container_selector:
            if container_selector.startswith('//'):
                container = response.xpath(container_selector)
            else:
                container = response.css(container_selector)

            if not container:
                return ""

        # 使用XPath查找包含标签文本的元素
        xpath_expr = f"//*[contains(text(), '{field_label}')]"
        label_elements = container.xpath(xpath_expr)

        if not label_elements:
            return ""

        label_element = label_elements[0]  # 使用第一个匹配的标签

        # 尝试提取标签后的文本（同一元素内）
        full_text = ' '.join(label_element.xpath('.//text()').getall())
        if full_text and field_label in full_text:
            # 分离标签和值
            parts = full_text.split(field_label, 1)
            if len(parts) > 1:
                value = parts[1].strip()
                if value:
                    return value

        # 尝试提取下一个兄弟元素的文本
        sibling = label_element.xpath('./following-sibling::*[1]')
        if sibling:
            text = sibling.xpath('.//text()').getall()
            if text:
                return '\n'.join([t.strip() for t in text if t.strip()])

        # 尝试提取标签元素的父元素下的其他元素文本
        parent = label_element.xpath('./..')
        if parent:
            # 获取父元素下的所有文本节点，排除标签元素自身的文本
            label_text = full_text
            parent_text = ' '.join(parent.xpath('.//text()').getall())
            if parent_text and label_text:
                # 尝试移除标签文本以获取剩余文本
                value_text = parent_text.replace(label_text, '', 1).strip()
                if value_text:
                    return value_text

        return ""

    def parse_course_title(self, title_text, pattern=None):
        """
        解析课程标题，提取课程名称和代码

        Args:
            title_text (str): 课程标题文本
            pattern (str, optional): 用于提取的正则表达式模式，默认提取括号中的课程代码

        Returns:
            tuple: (course_name, course_code)元组
        """
        if not title_text:
            return "", ""

        # 默认模式：查找括号中的课程代码，如"Computer Science (CS101)"
        if not pattern:
            pattern = r'(.*?)\s*\(([^)]+)\)\s*$'

        match = re.search(pattern, title_text)
        if match:
            name = match.group(1).strip()
            code = match.group(2).strip()
            return name, code

        # 替代模式：查找开头的课程代码，如"CS101 - Introduction to Programming"
        alt_pattern = r'^([A-Z0-9]+\s*[0-9A-Z]*)\s*[\s\-:]+\s*(.*?)$'
        match = re.search(alt_pattern, title_text)
        if match:
            code = match.group(1).strip()
            name = match.group(2).strip()
            return name, code

        # 如果没有匹配，返回完整标题作为名称，代码为空
        return title_text.strip(), ""

    def _css_matches(self, selector, css_selector):
        """
        检查元素是否匹配CSS选择器

        Args:
            selector (Selector): Scrapy选择器对象
            css_selector (str): CSS选择器

        Returns:
            bool: 是否匹配
        """
        # 这是一个简化的实现，仅支持简单的元素选择器
        if css_selector.startswith('.'):
            # 类选择器
            class_name = css_selector[1:]
            classes = selector.xpath('@class').get() or ""
            return class_name in classes.split()
        elif css_selector.startswith('#'):
            # ID选择器
            id_name = css_selector[1:]
            element_id = selector.xpath('@id').get() or ""
            return id_name == element_id
        else:
            # 元素选择器
            tag_name = css_selector.split('[')[0].split('.')[0].split('#')[0]
            return selector.xpath('name()').get().lower() == tag_name.lower()


class GlobalDataManager:
    """
    全局数据管理器，用于存储和关联爬取过程中的全局数据
    """

    def __init__(self):
        """初始化全局数据管理器"""
        self.global_data = {}

    def store_global_data(self, key, data):
        """
        存储全局数据

        Args:
            key (str): 数据键名
            data: 要存储的数据
        """
        self.global_data[key] = data

    def get_global_data(self, key, default=None):
        """
        获取全局数据

        Args:
            key (str): 数据键名
            default: 如果键不存在时返回的默认值

        Returns:
            存储的数据或默认值
        """
        return self.global_data.get(key, default)

    def enrich_item(self, item, mapping=None):
        """
        用全局数据丰富项目

        Args:
            item (Item): 要丰富的项目
            mapping (dict, optional): 全局数据键到项目字段的映射，如果为None则使用相同的键名

        Returns:
            Item: 丰富后的项目
        """
        if mapping is None:
            # 使用相同的键名
            for key, value in self.global_data.items():
                if key not in item or not item[key]:
                    item[key] = value
        else:
            # 使用映射
            for global_key, item_field in mapping.items():
                if global_key in self.global_data:
                    if item_field not in item or not item[item_field]:
                        item[item_field] = self.global_data[global_key]

        return item

    def clear(self):
        """清除所有存储的全局数据"""
        self.global_data.clear()