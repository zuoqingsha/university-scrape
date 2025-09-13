# 大学课程爬虫框架

这是一个灵活的爬虫框架，专为爬取大学课程数据设计。它能够处理各种类型的网站，特别是针对不同导航层级的大学课程网站进行了优化。

## 特点

- **灵活的导航系统**：自动适应不同大学网站的导航结构
- **可扩展的钩子系统**：通过钩子机制自定义爬取逻辑，无需修改框架代码
- **配置驱动**：通过JSON配置文件定义爬取行为，减少代码修改
- **高级数据提取**：支持基于标题、元素间内容等复杂提取模式
- **模块化设计**：组件化架构，便于维护和扩展
- **全局数据共享**：支持从外部页面提取数据，并在所有课程项目中共享

## 项目结构

```
university_scraper/
├── scrapy.cfg                          # Scrapy配置文件
├── requirements.txt                    # 依赖包列表
├── run_crawler.py                      # 爬虫运行工具
├── university_scraper/
│   ├── __init__.py
│   ├── items.py                        # 数据项定义
│   ├── middlewares.py                  # 中间件
│   ├── pipelines.py                    # 数据管道
│   ├── settings.py                     # 全局设置
│   ├── hooks/                          # 钩子系统
│   │   ├── __init__.py
│   │   └── spider_hooks.py             # 爬虫钩子定义
│   ├── spiders/
│   │   ├── __init__.py
│   │   ├── base_spider.py              # 基础爬虫类
│   │   ├── cambridge_spider.py         # 剑桥大学爬虫实现
│   │   ├── hybrid_spider.py            # 混合爬虫
│   │   ├── js_spider.py                # JavaScript爬虫
│   │   └── form_spider.py              # 表单交互爬虫
│   └── utils/
│       ├── __init__.py
│       ├── config_loader.py            # 配置加载工具
│       ├── selectors.py                # 选择器管理
│       ├── navigation.py               # 导航管理
│       ├── processors.py               # 数据处理器
│       └── scraping_utils.py           # 高级提取工具
└── site_configs/                       # 网站配置目录
    ├── base_config.json                # 基础共享配置
    ├── templates/                      # 配置模板
    │   ├── single_level.json           # 单级导航模板
    │   ├── two_level.json              # 两级导航模板
    │   └── three_level.json            # 三级导航模板
    └── config_*.json                   # 各大学配置文件
```

## 安装

1. 克隆仓库：
   ```
   git clone https://github.com/yourusername/university_scraper.git
   cd university_scraper
   ```

2. 安装依赖：
   ```
   pip install -r requirements.txt
   ```

3. 安装Splash（用于JavaScript渲染，可选）：
   ```
   docker pull scrapinghub/splash
   docker run -p 8050:8050 scrapinghub/splash
   ```

## 快速开始

### 1. 创建大学配置文件

在`site_configs`目录下创建一个新的配置文件，如`config_harvard.json`：

```json
{
  "site_name": "harvard",
  "site_type": "static",
  "start_urls": ["https://www.harvard.edu/academics/courses"],
  
  "selectors": {
    "course_code": {
      "type": "css",
      "value": ".course-code::text",
      "mode": "static"
    },
    "course_name": {
      "type": "css",
      "value": ".course-title::text",
      "mode": "static"
    },
    "description": {
      "type": "css",
      "value": ".course-description::text",
      "mode": "static"
    }
  },
  
  "navigation": {
    "levels": [
      {
        "name": "department",
        "link_selector": {
          "type": "css",
          "value": ".departments a::attr(href)"
        }
      },
      {
        "name": "course",
        "is_target": true,
        "link_selector": {
          "type": "css",
          "value": ".courses a::attr(href)"
        },
        "link_filter": {
          "type": "contains",
          "value": "/courses/"
        }
      }
    ]
  }
}
```

### 2. 运行爬虫

```bash
python run_crawler.py --university harvard
```

### 3. 创建自定义爬虫

如果需要更多自定义逻辑，可以创建一个专门的爬虫类：

```python
# university_scraper/spiders/harvard_spider.py
from .base_spider import BaseSpider

class HarvardSpider(BaseSpider):
    name = 'harvard'
    allowed_domains = ['harvard.edu']
    
    def before_start_crawler(self):
        """爬虫启动前的钩子"""
        self.logger.info("Harvard spider initialized")
    
    def customize_navigation(self, response, level):
        """自定义导航处理"""
        # 在这里添加自定义导航逻辑
        return None  # 返回None使用默认处理
    
    def before_parse_item(self, response, loader):
        """自定义字段提取"""
        # 处理课程标题
        title = response.css('h1.course-title::text').get()
        if title:
            parts = title.split(':')
            if len(parts) > 1:
                loader.add_value('course_code', parts[0].strip())
                loader.add_value('course_name', parts[1].strip())
```

## 钩子系统

钩子系统是框架的核心，允许你在不修改框架代码的情况下自定义爬取行为。以下是可用的钩子：

### 1. `before_start_crawler`

爬虫启动前调用，用于初始化资源或配置验证。

```python
def before_start_crawler(self):
    """自定义初始化逻辑"""
    self.logger.info("Spider initialized")
    # 可以在这里初始化其他资源
```

### 2. `after_external_pages`

外部页面处理完成后调用，可以自定义主爬取流程。

```python
def after_external_pages(self, results):
    """自定义外部页面后处理"""
    self.logger.info("External pages processed")
    # 自定义主爬取逻辑
    return self.create_requests(self.start_urls[0], self.parse_custom)
```

### 3. `customize_navigation`

自定义导航处理，可以完全覆盖默认导航行为。

```python
def customize_navigation(self, response, level):
    """自定义导航逻辑"""
    if level == 0 and 'courses' in response.url:
        # 提取特定链接
        links = response.css('a.special-course::attr(href)').getall()
        return [response.follow(link, self.parse_course) for link in links]
    return None  # 使用默认处理
```

### 4. `modify_link_extraction`

自定义链接提取，修改如何从页面提取导航链接。

```python
def modify_link_extraction(self, response, level, selector):
    """自定义链接提取"""
    if level == 1:  # 第二级导航
        # 使用特殊选择器
        links = response.css('div.featured a::attr(href)').getall()
        return links
    return None  # 使用默认提取
```

### 5. `before_parse_item`

解析目标项目前调用，可以自定义字段提取逻辑。

```python
def before_parse_item(self, response, loader):
    """自定义字段提取"""
    # 提取特殊格式的课程代码
    code = response.css('span.code::text').get()
    if code:
        loader.add_value('course_code', code)
```

### 6. `after_parse_item`

解析目标项目后调用，可以修改或丰富项目。

```python
def after_parse_item(self, item):
    """修改或丰富项目"""
    # 组合课程代码和名称
    if 'course_code' in item and 'course_name' in item:
        item['full_title'] = f"{item['course_code']}: {item['course_name']}"
    return item
```

## 高级功能

### 1. 外部页面处理

外部页面处理允许爬虫从特定页面提取与所有课程相关的数据，如入学要求、语言要求等。

```json
"external_pages": [
  {
    "url": "https://www.example.edu/international-requirements",
    "field": "international_requirements",
    "method": "extract_labeled_field",
    "params": {
      "field_label": "Entry Requirements",
      "container_selector": "div.requirements"
    }
  }
]
```

### 2. 高级提取器

框架提供了多种高级提取方法，处理复杂的提取场景：

```json
"advanced_extractors": {
  "description": {
    "method": "extract_by_heading",
    "params": {
      "heading_text": "Course Description",
      "heading_tags": ["h2", "h3"],
      "until_next_heading": true
    }
  },
  "prerequisites": {
    "method": "extract_between_elements",
    "params": {
      "start_selector": "h3.prereq-title",
      "end_selector": "div.next-section",
      "include_start": false
    }
  }
}
```

### 3. 配置模板和继承

使用模板减少重复配置，新网站可以继承和覆盖特定设置：

```json
{
  "template": "two_level",
  "site_name": "stanford",
  "start_urls": ["https://www.stanford.edu/courses"],
  
  "selectors": {
    "course_code": {
      "type": "css",
      "value": ".stanford-course-code::text"
    }
  }
}
```

## 适配新大学网站

当需要添加新的大学网站时，请按照以下步骤：

1. **分析网站结构**：确定导航层级、课程页面特征和数据提取方式
2. **创建配置文件**：在`site_configs`目录下创建新的配置文件
3. **选择适当的爬虫类型**：根据网站特性选择基础、混合或JS爬虫
4. **测试配置**：运行爬虫测试配置是否正确
5. **优化提取器**：根据需要添加高级提取器或自定义爬虫类

### 示例：适配一个有两级导航的大学网站

1. **创建配置文件** `config_example.json`：

```json
{
  "site_name": "example_university",
  "site_type": "static",
  "start_urls": ["https://www.example.edu/programs"],
  
  "navigation": {
    "levels": [
      {
        "name": "faculty",
        "link_selector": {
          "type": "css",
          "value": ".faculties a::attr(href)"
        }
      },
      {
        "name": "course",
        "is_target": true,
        "link_selector": {
          "type": "css",
          "value": ".courses a::attr(href)"
        }
      }
    ]
  },
  
  "selectors": {
    "course_code": {
      "type": "css",
      "value": ".course-header .code::text"
    },
    "course_name": {
      "type": "css",
      "value": ".course-header .title::text"
    },
    "credits": {
      "type": "css",
      "value": ".course-credits::text"
    },
    "description": {
      "type": "css",
      "value": ".course-description p::text"
    }
  }
}
```

2. **如果需要，创建自定义爬虫类**：

```python
# university_scraper/spiders/example_spider.py
from .base_spider import BaseSpider

class ExampleUniversitySpider(BaseSpider):
    name = 'example_university'
    allowed_domains = ['example.edu']
    
    def before_parse_item(self, response, loader):
        """自定义字段提取"""
        # 提取完整描述 (可能跨越多个段落)
        description_parts = response.css('.course-description p::text').getall()
        if description_parts:
            full_description = '\n'.join(part.strip() for part in description_parts)
            loader.add_value('description', full_description)
        
        # 提取其他字段...
```

## 常见问题解决

### 1. 爬虫找不到链接

检查选择器是否正确，可以在配置中使用备用选择器：

```json
"link_selector": {
  "type": "css",
  "value": ".courses a::attr(href), .programs a::attr(href)"
}
```

### 2. 外部页面处理后爬虫停止

确保`after_external_pages`钩子返回正确的请求，或者为`None`以使用默认处理：

```python
def after_external_pages(self, results):
    self.logger.info("External pages processed")
    # 返回None使用默认处理
    return None
```

### 3. 数据提取不完整

使用高级提取器处理复杂内容：

```python
def before_parse_item(self, response, loader):
    # 提取有标题的内容块
    self.extract_by_heading(
        response, 
        'learning_outcomes', 
        'Learning Outcomes', 
        ['h2', 'h3', 'h4'], 
        True
    )
```

## 最佳实践

1. **使用钩子而非继承**：优先使用钩子系统定制爬取逻辑，而不是通过继承修改框架行为
2. **逐步测试配置**：单独测试每个导航级别，确保链接提取正确
3. **使用配置模板**：为相似结构的网站创建和使用模板配置
4. **日志记录**：在钩子中添加适当的日志，便于调试
5. **增量开发**：先使用基本配置获取数据，再逐步添加高级功能

## 扩展框架

如果需要扩展框架功能，可以：

1. **添加新的钩子**：在`spider_hooks.py`中添加新的钩子方法
2. **扩展配置加载器**：修改`config_loader.py`支持更多配置选项
3. **添加新的提取方法**：在`scraping_utils.py`中添加新的提取函数
4. **创建专用爬虫**：针对特定类型的网站创建专门的爬虫基类

## 性能优化

1. **合理使用缓存**：启用HTTP缓存减少重复请求
2. **调整并发**：根据目标网站调整并发请求数
3. **选择性提取**：只提取必要的字段，减少处理时间
4. **分批处理**：大型网站考虑分批爬取，避免单次运行时间过长

## 贡献指南

欢迎贡献代码、报告问题或提出改进建议：

1. Fork项目仓库
2. 创建特性分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'Add amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 创建Pull Request

## 许可

本项目采用MIT许可证。
