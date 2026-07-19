# 🧠 心屿 — 心理健康平台

> 面向高校学生的智能心理健康服务平台  
> Django 5.1 · DeepSeek AI · DeepFace 情绪识别 · WebSocket 实时咨询

---

## 📖 项目简介

**心屿**是一款集 AI 心理评估、情绪树洞聊天、社区互助、在线咨询、情绪相机于一体的心理健康平台，旨在为高校学生提供全方位、智能化的心理支持服务。

### 核心功能

| 模块 | 功能 |
|------|------|
| 🔍 **AI 心理评估** | DeepSeek 生成个性化问卷，智能评分与报告 |
| 💬 **AI 情绪树洞** | 温暖陪伴型 AI 对话，支持多轮上下文 |
| 📸 **情绪相机** | DeepFace 人脸情绪识别，拍照即分析 |
| 👥 **社区互助** | 论坛发帖 + 支持小组，支持三级匿名 |
| 🎥 **在线咨询** | 辅导员-学生 1v1 实时咨询（WebSocket） |
| 📊 **数据分析** | 情绪周报 + 热力图 + 趋势分析 |
| 🫁 **自助疗愈** | 盒式呼吸引导等减压工具 |

---

## 🛠 技术栈

| 层级 | 技术 |
|------|------|
| 后端框架 | Django 5.1 |
| 数据库 | MySQL 8.0 |
| 实时通信 | Django Channels + WebSocket |
| AI 大模型 | DeepSeek API |
| 人脸识别 | DeepFace + OpenCV |
| 前端 | Django Templates + Bootstrap 5 + Font Awesome 6 |
| 认证 | Django Auth（自定义用户模型） |

---

## 📂 项目结构

```
mental_health_platform/
├── README.md                     ← 本文件
├── requirements.txt              ← Python 依赖
├── .gitignore
├── ARCHITECTURE.txt              ← 详细架构文档
└── src/                          ← 所有源码
    ├── manage.py                 ← Django 入口
    ├── config/                   ← Django 项目配置
    │   ├── settings.py
    │   ├── settings_local.example.py  ← 配置模板
    │   ├── urls.py
    │   ├── wsgi.py
    │   └── asgi.py
    ├── accounts/                 ← 用户系统
    ├── assessments/              ← AI 心理评估
    ├── chatbot/                  ← AI 情绪树洞
    ├── community/                ← 社区互助
    ├── counseling/               ← 在线咨询
    ├── emotion/                  ← 情绪分析引擎
    ├── analytics/                ← 数据分析
    ├── wellness/                 ← 自助疗愈
    ├── templates/                ← 前端模板
    └── static/                   ← 静态资源
```

---

## 🚀 快速开始

### 环境要求

- Python 3.10+
- MySQL 8.0+
- Git

### 1. 克隆项目

```bash
git clone git@github.com:hanshan650/mental_health_platform.git
cd mental_health_platform
```

### 2. 创建虚拟环境并安装依赖

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

pip install -r requirements.txt
```

### 3. 配置敏感信息

```bash
# 复制配置模板
cp src/config/settings_local.example.py src/config/settings_local.py
```

编辑 `src/config/settings_local.py`，填入真实值：

```python
SECRET_KEY = '你的Django密钥'
DEBUG = True

DB_NAME = 'mental_health_db'
DB_USER = 'root'
DB_PASSWORD = '你的数据库密码'
DB_HOST = 'localhost'
DB_PORT = '3306'

DEEPSEEK_API_KEY = '你的DeepSeek API密钥'
```

> ⚠️ **注意**：`settings_local.py` 已被 `.gitignore` 排除，不会提交到 Git。  
> 不要将真实密钥写在 `settings.py` 中！

### 4. 初始化数据库

```bash
cd src
python manage.py migrate
python manage.py createsuperuser
```

### 5. 启动服务

```bash
# 开发模式（HTTP only）
python manage.py runserver

# 完整模式（HTTP + WebSocket，需要 Daphne）
daphne -p 8000 config.asgi:application
```

访问 http://localhost:8000

---

## 🔒 安全说明

| 措施 | 说明 |
|------|------|
| 敏感配置分离 | 密钥/密码存放在 `settings_local.py`（Git 忽略） |
| 配置模板 | `settings_local.example.py` 提供占位模板 |
| 依赖排除 | `__pycache__`、`.env`、IDE 配置等均不上传 |
| 邮箱隐私 | 使用 GitHub noreply 邮箱提交 |

---

## 📄 许可证

本项目仅用于学术研究与毕业设计。

---

## 👤 作者

- GitHub: [@hanshan650](https://github.com/hanshan650)
