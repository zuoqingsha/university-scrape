# 大学课程爬虫系统

## 项目概述 

大学课程爬虫系统是一个专门设计用于爬取全球高校本科和研究生课程信息的高度可配置、可扩展的框架。该系统能够处理各种不同类型的大学网站，包括静态页面、动态加载内容、表单交互等，并以结构化的方式收集和整理课程信息。

这个系统的主要目标是提供一个统一的框架，能够有效地爬取40所大学的本科和研究生网站，共计80个目标网站，同时保持良好的可维护性和扩展性。

## 核心特性

- **灵活的配置驱动设计**：通过JSON配置文件定义爬取逻辑，减少代码修改
- **增强型钩子系统**：提供全面的扩展点，允许自定义各阶段的爬取行为
- **多层导航支持**：能够处理复杂的多级网站导航结构
- **高级内容提取**：支持基于标题、元素间关系等的复杂内容提取
- **多种网站类型支持**：包括静态网站、JavaScript渲染网站、表单交互网站等
- **全局数据共享**：支持从外部页面提取通用数据并用于所有课程项目
- **数据标准化**：统一处理不同来源的数据字段和格式
- **模块化设计**：组件间低耦合，便于单独维护和扩展

## 系统架构

### 项目结构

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
│   │   ├── manchester_spider.py        # 曼彻斯特大学爬虫
│   │   ├── cambridge_spider.py         # 剑桥大学爬虫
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
    ├── config_manchester.json          # 曼彻斯特大学配置
    ├── config_cambridge.json           # 剑桥大学配置
    └── config_*.json                   # 其他大学配置文件
```

### 核心组件

1. **BaseSpider** - 基础爬虫类，整合了配置加载、导航处理、数据提取和钩子系统
2. **EnhancedSpiderHooks** - 增强型钩子系统，提供全面的扩展点
3. **ConfigLoader** - 配置加载器，处理和验证网站配置
4. **NavigationManager** - 导航管理器，处理多级网站导航
5. **SelectorManager** - 选择器管理器，管理字段提取选择器
6. **ScrapingUtils** - 高级内容提取工具，提供复杂数据提取方法
7. **DataProcessors** - 数据处理器，处理数据转换和清洗
8. **GlobalDataManager** - 全局数据管理器，处理共享数据

### 信息流

![系统信息流](https://via.placeholder.com/800x400?text=爬虫系统信息流图)

1. **配置加载** → 读取JSON配置，初始化爬虫组件
2. **外部页面处理** → 提取全局共享数据（如语言要求、学费标准等）
3. **主爬虫流程** → 使用增强型钩子执行网站导航
4. **内容提取** → 通过选择器和高级提取工具获取详细信息
5. **数据处理** → 通过处理器清洗和标准化数据
6. **管道处理** → 输出最终结构化数据

## 爬虫类型

系统支持多种类型的爬虫，以应对不同的网站技术：

1. **BaseSpider** - 基础爬虫，适用于静态内容网站
2. **HybridSpider** - 混合爬虫，处理部分需要JavaScript渲染的网站
3. **JsSpider** - JavaScript爬虫，处理大量动态内容的网站
4. **FormSpider** - 表单爬虫，处理需要表单交互的网站

## 增强型钩子系统

增强型钩子系统是本项目的核心创新，它提供了细粒度的控制点，使爬虫能够适应各种不同的网站结构。钩子系统分为以下几类：

1. **初始化与配置钩子** - 控制爬虫启动和配置过程
2. **导航与URL处理钩子** - 控制如何在网站间导航
3. **内容提取钩子** - 控制如何提取不同类型的内容
4. **特殊页面与场景处理钩子** - 处理特殊页面和场景
5. **响应与错误处理钩子** - 处理响应和错误情况
6. **终止与资源清理钩子** - 控制爬虫结束和资源清理

详细钩子说明请参见[钩子系统使用文档](hooks-usage-docs.md)。

## 配置系统

系统使用JSON配置文件来定义爬取行为。配置文件包含以下主要部分：

- **基本信息** - 网站名称、类型、起始URL等
- **选择器配置** - 定义如何提取各个字段
- **导航配置** - 定义网站的导航层级和方式
- **高级提取器** - 定义复杂内容的提取方法
- **外部页面配置** - 定义需要从单独页面提取的全局数据
- **设置配置** - 爬虫的运行参数和选项

配置示例：
```json
{
  "site_name": "manchester",
  "site_type": "static",
  "start_urls": ["https://www.manchester.ac.uk/study/undergraduate/courses/2025/xml/"],
  
  "selectors": {
    "course_name": {
      "type": "xpath",
      "value": "//div[@class='title']/a/text()[1]",
      "mode": "static"
    },
    "degree": {
      "type": "css",
      "value": "div.degree::text",
      "mode": "static"
    }
  },
  
  "navigation": {
    "levels": [
      {
        "name": "course_list",
        "link_selector": {
          "type": "xpath",
          "value": "//div[@class='title']/a/@href"
        }
      },
      {
        "name": "course",
        "is_target": true
      }
    ]
  }
}
```

## 运行爬虫

系统提供了多种方式运行爬虫：

1. **通用运行脚本**：
```bash
python run_crawler.py --university manchester
```

2. **大学特定脚本**：
```bash
python run_manchester_script.py --year 2025
```

3. **批量运行**：
```bash
python run_crawler.py --all --parallel
```

## 数据输出

系统默认将爬取的数据以JSON格式输出到`data/{university}/{date}.json`目录。输出数据结构示例：

```json
{
  "course_name": "Computer Science",
  "degree": "BSc",
  "duration": "3 years",
  "ucas": "G400",
  "course_code": "G400",
  "description": "This course focuses on the foundations of computer science...",
  "international_fees": "25,000",
  "international_baccalaureate": "36 points overall with 6,6,6 at Higher Level...",
  "english_language": "IELTS 6.5 with no less than 6.0 in any component",
  "university": "University of Manchester",
  "url": "https://www.manchester.ac.uk/study/undergraduate/courses/2025/00123/bsc-computer-science/",
  "spider": "manchester",
  "crawl_time": "2025-03-21 08:33:45"
}
```

## 数据管道

系统包含多个数据处理管道，用于处理和转换爬取的数据：

1. **UniversityScraperPipeline** - 主数据处理管道，负责数据清洗和标准化
2. **JsonExportPipeline** - JSON导出管道，将数据保存为JSON文件
3. **可选的其他管道** - 如CSV导出、数据库存储等

## 扩展新大学

要添加新大学爬虫，需要以下步骤：

1. **创建配置文件** - 在`site_configs`目录创建新的配置文件
2. **实现必要的钩子** - 创建一个大学特定的爬虫类，继承BaseSpider并实现必要的钩子
3. **配置测试** - 使用run_crawler.py脚本测试爬虫
4. **优化和微调** - 根据测试结果优化配置和钩子实现

示例：创建新大学爬虫
```python
# university_scraper/spiders/harvard_spider.py
from .base_spider import BaseSpider

class HarvardSpider(BaseSpider):
    name = 'harvard'
    allowed_domains = ['harvard.edu']
    
    def before_start_crawler(self):
        self.logger.info("Harvard spider initialized")
    
    def extract_course_details(self, response, context=None):
        # 提取课程详情
        return {
            'course_description': self.scraping_utils.extract_by_heading(
                response, 'Course Description', ['h2']
            ),
            'instructors': response.css('.faculty-list .name::text').getall(),
            'credits': response.css('.course-credits::text').get()
        }
```

## 多样化站点处理

### 静态网站

对于静态内容网站，系统使用基础爬虫和标准选择器：

```json
{
  "site_type": "static",
  "selectors": {
    "course_name": {
      "type": "css",
      "value": "h1.course-title::text",
      "mode": "static"
    }
  }
}
```

### JavaScript渲染网站

对于需要JavaScript渲染的网站，系统使用JsSpider和Splash服务：

```json
{
  "site_type": "js",
  "settings": {
    "splash_wait": 3,
    "wait_for_selectors": [".course-list"]
  },
  "selectors": {
    "course_name": {
      "type": "css",
      "value": "h1.course-title::text",
      "mode": "js"
    }
  }
}
```

### 表单交互网站

对于需要表单提交的搜索或过滤页面，系统使用FormSpider：

```json
{
  "site_type": "form",
  "form": {
    "fixed_params": {
      "level": "undergraduate",
      "year": "2025"
    },
    "submit": {
      "method": "GET"
    },
    "result_type": "list"
  }
}
```

## 高级内容提取

系统支持多种高级内容提取方法：

1. **extract_by_heading** - 从特定标题后提取内容
2. **extract_between_elements** - 提取两个元素之间的内容
3. **extract_labeled_field** - 提取标签-值结构的内容

示例：
```json
"advanced_extractors": {
  "description": {
    "method": "extract_by_heading",
    "params": {
      "heading_text": "Course Description",
      "heading_tags": ["h2", "h3"],
      "until_next_heading": true
    }
  }
}
```

## 性能优化

系统包含多种性能优化措施：

1. **延迟控制** - 使用自动节流(AutoThrottle)控制请求速度
2. **缓存支持** - 启用HTTP缓存，减少重复请求
3. **并行爬取** - 支持多进程并行爬取多个大学
4. **选择性渲染** - 只为必要的页面启用JavaScript渲染
5. **高效选择器** - 优先使用高效的CSS和XPath选择器

## 错误处理与鲁棒性

系统包含全面的错误处理机制：

1. **重试机制** - 自动重试失败的请求
2. **错误页面检测** - 通过钩子检测和处理错误页面
3. **回退策略** - 当主要提取方法失败时使用备选方法
4. **日志记录** - 详细记录爬虫活动和错误信息
5. **状态恢复** - 支持保存和恢复爬取状态

## 部署建议

### 必要软件

- Python 3.8+
- Scrapy 2.5+
- Splash (用于JavaScript渲染)
- 其他依赖(参见requirements.txt)

### 推荐配置

- 4核CPU
- 8GB内存
- 100GB存储空间
- 稳定网络连接

### 部署流程

1. 安装依赖：
```bash
pip install -r requirements.txt
```

2. 设置Splash服务(JavaScript渲染需要)：
```bash
docker run -p 8050:8050 scrapinghub/splash
```

3. 检查配置文件：
```bash
python run_crawler.py --list
```

4. 设置定时任务，定期更新数据：
```bash
crontab -e
# 添加以下内容，每周一凌晨2点运行
0 2 * * 1 cd /path/to/university_scraper && python run_crawler.py --all >> /var/log/crawler.log 2>&1
```

## 未来扩展

系统设计考虑了未来扩展性，可以在以下方向拓展：

1. **自动配置生成** - 开发工具自动生成网站配置
2. **机器学习增强** - 使用机器学习改进内容提取和识别
3. **分布式爬取** - 支持跨多个服务器的分布式爬取
4. **实时更新检测** - 自动检测和爬取更新的内容
5. **可视化管理界面** - 添加Web界面管理和监控爬虫

## 常见问题解决

### 爬虫无法启动

- 检查配置文件格式
- 确保Splash服务正在运行(针对JS爬虫)
- 检查网络连接和防火墙设置

### 提取数据不完整

- 检查选择器是否正确
- 查看目标网站是否已更改布局
- 检查日志中的警告和错误

### 爬取速度慢

- 调整CONCURRENT_REQUESTS参数
- 减少DOWNLOAD_DELAY值
- 确保只在必要时使用JavaScript渲染

### JavaScript渲染问题

- 增加splash_wait时间
- 添加特定的wait_for_selectors
- 检查Splash服务状态和资源使用

## 结论

大学课程爬虫系统通过灵活的配置、强大的钩子系统和模块化设计，实现了对各种不同大学网站的高效爬取。系统特别适合大规模爬取项目，能够处理40所大学的本科和研究生网站(共80个网站)，并保持良好的可维护性和扩展性。

增强型钩子系统是本项目的核心创新，它提供了细粒度的控制点，使每个大学的爬虫能够专注于其特有的逻辑，而不必修改框架核心代码。这种设计使系统能够有效地适应各种不同的网站结构和技术特点，同时保持代码的清晰性和可维护性。

通过本系统，可以构建一个全面的大学课程数据库，为学生、教育机构和研究人员提供宝贵的信息资源。