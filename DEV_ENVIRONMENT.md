# 开发环境准备（Windows + PowerShell + Docker）

本文档列出在 Windows 上搭建本项目开发环境的最小步骤，包含 Python、Node、Docker 与必要环境变量。

1. 系统要求
- Windows 10/11
- 安装 Git
- 推荐安装 WSL2（可选，但 PowerShell 也可工作）

2. 安装 Python
- 建议 Python 3.9 或 3.10（与 `backend/requirements.txt` 兼容）
- 在 PowerShell 中验证：
```
python --version
```

3. 后端准备（PowerShell）

```powershell
cd d:\项目\吃货废物导航\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 可选：设置环境变量（覆盖默认配置）
# 在 PowerShell 中使用 $env:VARIABLE = "value" 进行临时设置，例如：
# $env:DATABASE_URL = "mysql+pymysql://root:root@127.0.0.1:3306/foodnav?charset=utf8mb4"
# $env:REDIS_URL = "redis://127.0.0.1:6379/0"

# 运行开发服务器
uvicorn app.main:app --reload --port 8000
```

4. 前端准备（PowerShell / Node）

安装 Node.js（推荐 16+），然后：

```powershell
cd d:\项目\吃货废物导航\frontend
npm install --legacy-peer-deps
npm run dev
```

5. 使用 Docker Compose（可选，本机需安装 Docker Desktop）

启动服务：
```powershell
cd d:\项目\吃货废物导航
docker compose up -d
```

注意：如果你的系统没有安装 `docker`，上面命令会失败（这是之前遇到的情况）。请先安装 Docker Desktop 并确保 Docker CLI 可用。

6. 环境变量示例 (`.env.example`)

```env
DATABASE_URL=mysql+pymysql://root:root@127.0.0.1:3306/foodnav?charset=utf8mb4
REDIS_URL=redis://127.0.0.1:6379/0
SECRET_KEY=change-me-to-a-secure-random-string
```

将此文件复制为 `.env` 并根据实际情况修改。

---

完成上述步骤后，你应该能在本地通过 `http://localhost:8000/health` 检查后端服务，通过 vite 提供的端口打开前端开发页面。
