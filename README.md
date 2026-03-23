# 企业微信代开发应用

[![CI](https://github.com/your-org/wecom-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/your-org/wecom-agent/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

## 项目简介

这是一个基于 Python Flask 的企业微信代开发应用，用于读取客户的通讯录、审批内容详情、日程等信息，并进行统计分析和通知。支持企业微信 OAuth2.0 扫码登录。

## 功能特性

- **通讯录管理**: 自动同步企业微信通讯录，支持部门和成员管理
- **审批管理**: 获取审批模板和审批记录，支持审批统计分析
- **日程管理**: 同步日历和日程事件，支持日程统计
- **定时任务**: 自动定时同步数据和生成统计报告
- **通知服务**: 支持企业微信消息、群机器人和邮件通知
- **统计报告**: 自动生成日报、周报、月报
- **扫码登录**: 支持企业微信 OAuth2.0 扫码登录，获取用户信息

## 快速开始

### 环境要求

- Python 3.10+
- MySQL 5.7+ 或 8.0+

### 安装步骤

1. **克隆项目**

```bash
git clone https://github.com/your-org/wecom-agent.git
cd wecom-agent
```

2. **创建虚拟环境并安装依赖**

```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

3. **配置**

```bash
cp config/config.example.yaml config/config.yaml
# 编辑 config/config.yaml 填写企业微信和数据库配置
```

4. **初始化数据库**

```bash
python scripts/init_db.py
```

5. **启动应用**

```bash
python app.py
```

访问 http://localhost:8080 即可看到登录页面。

## 项目结构

```
wecom-agent/
├── .github/                  # GitHub 配置
│   ├── workflows/           # CI/CD 工作流
│   ├── ISSUE_TEMPLATE/      # Issue 模板
│   └── PULL_REQUEST_TEMPLATE.md
├── api/                     # API 接口层
│   ├── login.py            # 登录相关 API
│   ├── contacts.py         # 通讯录 API
│   ├── approvals.py         # 审批 API
│   ├── calendars.py        # 日程 API
│   └── webhook.py          # 回调处理
├── config/                  # 配置文件
│   ├── config.example.yaml # 配置模板
│   └── __init__.py
├── models/                  # 数据模型层
│   ├── database.py
│   ├── contact.py
│   ├── approval.py
│   └── calendar.py
├── services/                 # 服务层
│   ├── wecom_client.py     # 企业微信 API 客户端
│   ├── contact_sync.py
│   ├── approval_sync.py
│   └── calendar_sync.py
├── scheduler/               # 定时任务
│   └── tasks.py
├── notifications/           # 通知服务
│   ├── notifier.py
│   └── report_generator.py
├── utils/                   # 工具类
│   ├── config.py
│   ├── logger.py
│   └── security.py
├── templates/               # HTML 模板
│   ├── login.html
│   └── success.html
├── static/                  # 静态资源
├── scripts/                 # 脚本
│   └── init_db.py
├── logs/                    # 日志目录
├── ssl/                     # SSL 证书
├── app.py                  # 应用入口
├── callback_server.py       # 回调服务
├── requirements.txt         # 依赖列表
├── .gitignore
├── .env.example
├── CONTRIBUTING.md
├── LICENSE
└── README.md
```

## 配置说明

### 企业微信配置

在企业微信管理后台创建应用后，获取以下信息：

```yaml
wecom:
  corp_id: "企业ID"
  agent_id: "应用AgentID"
  secret: "应用Secret"
  token: "回调Token"
  encoding_aes_key: "回调EncodingAESKey"
  callback_url: "回调地址"
  oauth_callback_url: "OAuth回调地址"
```

### 数据库配置

```yaml
database:
  host: "localhost"
  port: 3306
  username: "root"
  password: "password"
  database: "wecom_agent"
```

## API 接口

### 认证相关

| 接口 | 方法 | 说明 |
|------|------|------|
| `/` | GET | 登录页面 |
| `/api/login/wxcallback` | GET | 微信 OAuth 回调 |
| `/success` | GET | 登录成功页面 |

### 通讯录

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/contacts/sync` | POST | 手动同步通讯录 |
| `/api/contacts/departments` | GET | 获取部门列表 |
| `/api/contacts/contacts` | GET | 获取成员列表 |
| `/api/contacts/statistics` | GET | 获取通讯录统计 |

### 审批

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/approvals/sync` | POST | 手动同步审批 |
| `/api/approvals/templates` | GET | 获取审批模板 |
| `/api/approvals/list` | GET | 获取审批列表 |
| `/api/approvals/statistics` | GET | 获取审批统计 |

### 日程

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/calendars/sync` | POST | 手动同步日程 |
| `/api/calendars/list` | GET | 获取日历列表 |
| `/api/calendars/events` | GET | 获取日程列表 |
| `/api/calendars/statistics` | GET | 获取日程统计 |

### 其他

| 接口 | 方法 | 说明 |
|------|------|------|
| `/health` | GET | 健康检查 |
| `/api/status` | GET | 服务状态 |
| `/api/notify/test` | POST | 测试通知 |

## 开发指南

详细的开发指南请参考 [CONTRIBUTING.md](CONTRIBUTING.md)。

### 代码规范

- 遵循 PEP 8 风格指南
- 使用 Black 格式化代码
- 使用 Flake8 检查代码

### 运行测试

```bash
pytest tests/ -v
```

## 部署

### 使用 Docker

```bash
docker build -t wecom-agent .
docker run -d -p 8080:8080 \
  -v $(pwd)/config/config.yaml:/app/config/config.yaml \
  wecom-agent
```

### 使用 Docker Compose

```yaml
version: '3.8'
services:
  app:
    build: .
    ports:
      - "8080:8080"
    volumes:
      - ./config:/app/config
      - ./logs:/app/logs
    depends_on:
      - mysql
  mysql:
    image: mysql:8.0
    environment:
      MYSQL_ROOT_PASSWORD: password
      MYSQL_DATABASE: wecom_agent
```

### 生产环境

建议使用 Nginx 反向代理 + HTTPS，并使用 Gunicorn 或 uWSGI 运行 Flask 应用。

## 定时任务

默认定时任务：

| 任务 | 说明 | 执行时间 |
|------|------|----------|
| sync_contacts | 通讯录同步 | 每60分钟 |
| sync_approvals | 审批同步 | 每30分钟 |
| sync_calendars | 日程同步 | 每15分钟 |
| daily_report | 日报生成 | 每天 9:00 |
| weekly_report | 周报生成 | 每周一 9:30 |
| monthly_report | 月报生成 | 每月1日 10:00 |

## 注意事项

1. 企业微信应用需要开通相应的权限（通讯录读取、审批权限等）
2. 确保服务器时间正确，以免影响定时任务执行
3. 敏感信息请妥善保管，避免泄露
4. 生产环境务必使用 HTTPS

## License

MIT License - 详见 [LICENSE](LICENSE) 文件
