# 吃货废物导航

项目简介：基于 FastAPI 的后端与 Vue3 + Ant Design Vue 的前端，提供智能点餐推荐与本地生活服务功能。此仓库为毕业设计/原型工程。

目录说明：
- `frontend/` — 前端（Vite + Vue3）代码
- `backend/` — 后端（FastAPI）代码
- `db_init.sql` — 数据库初始化脚本
- `mysql设计.md` — MySQL 设计说明
- `技术框架.md` — 技术框架说明
- `日常开发计划_按天.md` — 开发计划

快速开始（开发环境）

1. 后端（需要 Python 3.8+）：
   - 进入 `backend` 目录，创建虚拟环境并安装依赖：
   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   uvicorn app.main:app --reload --port 8000
   ```

2. 前端（需要 Node.js 16+）：
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

请参阅各子目录的 README 以获取更详细的开发说明。
