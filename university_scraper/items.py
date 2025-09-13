# university_scraper/items.py
import scrapy
from w3lib.html import remove_tags

# 为了兼容不同版本的Scrapy，尝试不同的导入路径
try:
    # 较新版本的Scrapy
    from itemloaders.processors import TakeFirst, Join, MapCompose
except ImportError:
    try:
        # 旧版本的Scrapy
        from scrapy.loader.processors import TakeFirst, Join, MapCompose
    except ImportError:
        # 如果都失败了，定义简单的替代品
        class TakeFirst:
            def __call__(self, values):
                for value in values:
                    if value is not None and value != '':
                        return value
                return ''


        class Join:
            def __init__(self, separator=u' '):
                self.separator = separator

            def __call__(self, values):
                return self.separator.join(str(v) for v in values)


        class MapCompose:
            def __init__(self, *functions, **kwargs):
                self.functions = functions

            def __call__(self, values):
                result = []
                for value in values:
                    for func in self.functions:
                        value = func(value)
                    result.append(value)
                return result


def clean_text(text):
    """清理文本，移除多余空白"""
    if text is None:
        return ""
    return text.strip()


def normalize_credits(value):
    """标准化学分格式"""
    if not value:
        return None

    # 尝试转换为浮点数
    try:
        value = value.replace(',', '.')
        return float(value)
    except (ValueError, TypeError):
        return value


class CourseItem(scrapy.Item):
    """
    课程数据项，定义所有课程可能包含的字段
    使用动态字段机制支持不在此定义的字段
    """
    # 基本信息
    url = scrapy.Field(
        output_processor=TakeFirst()
    )
    source_url = scrapy.Field(
        output_processor=TakeFirst()
    )
    university = scrapy.Field(
        input_processor=MapCompose(remove_tags, clean_text),
        output_processor=TakeFirst()
    )
    department = scrapy.Field(
        input_processor=MapCompose(remove_tags, clean_text),
        output_processor=TakeFirst()
    )

    # 课程信息
    course_code = scrapy.Field(
        input_processor=MapCompose(remove_tags, clean_text),
        output_processor=TakeFirst()
    )
    course_name = scrapy.Field(
        input_processor=MapCompose(remove_tags, clean_text),
        output_processor=TakeFirst()
    )
    description = scrapy.Field(
        input_processor=MapCompose(remove_tags, clean_text),
        output_processor=Join('\n')
    )
    credits = scrapy.Field(
        input_processor=MapCompose(remove_tags, clean_text, normalize_credits),
        output_processor=TakeFirst()
    )

    # 教学信息
    instructors = scrapy.Field(
        input_processor=MapCompose(remove_tags, clean_text),
        output_processor=Join(', ')
    )
    prerequisites = scrapy.Field(
        input_processor=MapCompose(remove_tags, clean_text),
        output_processor=Join(', ')
    )
    schedule = scrapy.Field(
        input_processor=MapCompose(remove_tags, clean_text),
        output_processor=TakeFirst()
    )
    location = scrapy.Field(
        input_processor=MapCompose(remove_tags, clean_text),
        output_processor=TakeFirst()
    )

    # 注册信息
    available_seats = scrapy.Field(
        input_processor=MapCompose(remove_tags, clean_text),
        output_processor=TakeFirst()
    )
    enrollment_status = scrapy.Field(
        input_processor=MapCompose(remove_tags, clean_text),
        output_processor=TakeFirst()
    )
    term = scrapy.Field(
        input_processor=MapCompose(remove_tags, clean_text),
        output_processor=TakeFirst()
    )


    # Add these fields to the CourseItem class:

    # Cambridge University specific fields
    course_outline = scrapy.Field(
        input_processor=MapCompose(remove_tags, clean_text),
        output_processor=Join('\n')
    )
    key_information = scrapy.Field(
        input_processor=MapCompose(remove_tags, clean_text),
        output_processor=TakeFirst()
    )
    minimum_offer_level = scrapy.Field(
        input_processor=MapCompose(remove_tags, clean_text),
        output_processor=TakeFirst()
    )
    english_requirements = scrapy.Field(
        input_processor=MapCompose(remove_tags, clean_text),
        output_processor=TakeFirst()
    )
    # 特殊方法允许动态添加字段
    def __setitem__(self, key, value):
        """
        重写设置项方法，允许动态添加字段
        """
        if key not in self.fields:
            self.fields[key] = scrapy.Field(
                input_processor=MapCompose(remove_tags, clean_text),
                output_processor=TakeFirst()
            )
        super(CourseItem, self).__setitem__(key, value)