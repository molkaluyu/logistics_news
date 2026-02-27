# 物流网站新闻采集系统

## 开发环境

本项目采用远程 Docker 容器开发，本地通过 Mutagen 实时同步文件。

- **远程服务器**：`ssh vnpy-server`（221.239.48.147:18151，用户 liamlu）
- **远程项目路径**：`/home/liamlu/logistics_news`
- **本地项目路径**：`/Users/liam/Projects/logistics_news`
- **Mutagen 同步会话**：`logistics-news`

### 执行规则

- 文件编辑：在本地进行，Mutagen 自动同步到远程
- 运行命令（安装依赖、启动服务、测试等）：通过 SSH 在远程执行
  ```bash
  ssh vnpy-server "cd ~/logistics_news && <命令>"
  ```
- 不要在本地直接运行项目的服务端代码

## 项目概述

自动化新闻采集系统，从多个物流/货代/航运公司网站首页新闻区块提取文章，结构化存储并上传远程服务器。使用豆包大模型（火山引擎 ARK，兼容 OpenAI 格式）替代传统 CSS 选择器/XPath 解析。

## 技术栈

- Python 3.10+
- Playwright（无头浏览器）
- 豆包大模型 API（火山引擎 ARK）
- pydantic-settings（配置管理）
- 企业微信机器人 Webhook（通知）
- cron / APScheduler（定时调度）

## 目录结构

```
logistics_news/
├── CLAUDE.md
├── README.md
├── requirements.txt
├── .env.example / .env（gitignore）
├── .gitignore
├── config/
│   ├── __init__.py
│   ├── settings.py          # pydantic-settings 配置
│   └── websites.yaml        # 网站列表
├── src/
│   ├── __init__.py
│   ├── html_cleaner.py      # HTML 简化/去噪
│   ├── extractor.py         # LLM 提取（新闻链接 + 文章详情）
│   ├── browser.py           # Playwright 浏览器管理
│   ├── uploader.py          # 远程服务器上传
│   ├── notifier.py          # 企业微信通知
│   └── crawler.py           # 主采集流程编排
├── main.py
├── tests/
│   ├── test_html_cleaner.py
│   ├── test_extractor.py
│   └── fixtures/
└── logs/
```

## 实现顺序

1. html_cleaner.py + 单元测试
2. config/（settings.py + websites.yaml + .env.example）
3. extractor.py（依赖 html_cleaner + 豆包 API）
4. browser.py（Playwright 封装）
5. uploader.py + notifier.py
6. crawler.py（串联所有模块）
7. main.py
8. 端到端测试

## 关键设计决策

- 豆包 API temperature=0.1，提取任务需要稳定输出
- HTML 简化后再传 LLM，节省 token 成本
- 单篇文章失败不中断流程，记录错误继续
- 所有外部调用需有 timeout 和异常处理
- parse_json_from_llm 要容错 LLM 输出格式变化
