# 🚗 二手车 AI 智能评估系统

基于 **LangGraph** 工作流引擎 + **多模态大模型** 的二手车全链路管理平台。

## ✨ 核心功能

| 模块 | 功能 |
|------|------|
| 🚗 **车辆评估** | 多角度拍照 → AI 识别品牌/车型/损伤 → 自动估价 → 人在回路审核 |
| 🎨 **展台图生成** | 图生图技术，将原车照片转为专业展厅效果图 |
| 🔍 **智能搜索** | 条件筛选 + 自然语言搜索 + 相似车型推荐 |
| 📅 **预约管理** | 自动分配销售（含排班/权重/品牌专长）+ 权限控制 |
| 🔧 **售后保养** | RAG 检索保养知识库 → AI 生成个性化保养计划 |
| 📊 **网关统计** | Token 消耗实时统计 + 成本管控 + 调用日志 |

## 🛠 技术栈

- **后端**: Python 3.10+ / FastAPI / LangGraph / SQLAlchemy
- **AI**: Agnes-2.0-Flash（多模态）/ ChromaDB（RAG）/ Sentence-Transformers
- **数据库**: SQLite（开发）/ PostgreSQL（生产）
- **部署**: Docker / docker-compose / K8s（计划中）
- **前端**: Vue 3（管理后台）

## 🚀 快速开始

### 1. 克隆项目

```
git clone <your-repo-url>
cd car_agent
```

### 2. 配置环境变量
```
cp .env.example .env
```


### 3.Docker 启动（推荐）
```
docker-compose up -d
```

### 4. 本地启动（开发）
```
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 5. 访问
- API 文档: http://localhost:8000/docs
- 管理后台: http://localhost:5173（需单独启动前端）


## 📖 API 接口

- API 文档: http://localhost:8000/docs

## 📁 项目结构

car_agent/
├── app/
│   ├── api/              # API 路由（7个模块）
│   ├── agents/           # LangGraph 工作流
│   │   ├── state.py      # 全局状态定义
│   │   └── graph.py      # 核心编排图
│   ├── services/         # 业务逻辑层
│   │   ├── model_client.py    # LLM 统一网关
│   │   ├── rag_service.py     # RAG 检索
│   │   ├── appointment_service.py
│   │   ├── maintenance_service.py
│   │   └── recommendation_service.py
│   ├── models/           # ORM 模型
│   ├── schemas/          # Pydantic 请求/响应模型
│   ├── core/             # 配置/数据库/安全
│   └── middleware/        # 中间件
├── data/                 # 运行时数据
├── docker-compose.yml
├── Dockerfile
└── requirements.txt

## 🔐 角色权限

| 角色 | 权限 |
|------|------|
| admin | 查看全部预约、管理所有资源 |
| sales	| 只看分配给自己的预约、确认/取消 |
| customer | 创建预约、取消自己的预约 |


## 📝 License

### MIT
---

## 6. 可选：`.env.example`

```bash
# Agnes AI 密钥
AGNES_API_KEY=your_api_key_here

# 模型供应商选择
LLM_PROVIDER=agnes_flash
VISION_PROVIDER=agnes_flash
VIDEO_PROVIDER=agnes_video

# 数据库
DATABASE_URL=sqlite:///./car_agent.db

# 日志
LOG_LEVEL=INFO
LOG_FORMAT=json