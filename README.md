# Fullstack PDE Studio

沿用 `fullstack-bom` 工程风格打造的精简全栈 PDE（Prototype Driven Engineering）原型工作台：
- **后端**：FastAPI + PostgreSQL (`psycopg3` 显式异步 SQL，无 ORM、无 Redis)，默认端口 `8002`。
- **前端**：Vue 3.5 + TypeScript + Vite + pnpm，沿用深蓝侧边栏 + 顶栏管理台风格，生产子路径 `/pde/`。
- **核心能力**：多项目 PDE 持久化、页面树（含右键新建子页面与字段继承）、四类画布（中后台列表/表单录入/审批流/数据大屏）、字段契约与组件属性编辑、版本快照与回滚、独立 HTML 导出、本地模拟 AI 指令修改。

## 本地快速启动

```bash
# 1. 配置环境变量并建库建表
cp backend/.env.example backend/.env
cd backend && python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
PYTHONPATH=. .venv/bin/python src/infra/migrate.py

# 2. 安装前端依赖
cd ../frontend && pnpm install

# 3. 根目录一键启动（后端 8002 + 前端 5176）
cd .. && make dev
```

访问地址：`http://localhost:5176/pde/`

## 生产打包与部署

```bash
# 仅打包到 release/fullstack-pde-prod.zip
python3 build.py

# 打包并自动上传到服务器执行 /opt/deploy_pde.sh
python3 build.py --deploy --host aliyun3d

# 拉取线上后端与 Nginx 日志
python3 getLogs.py --host aliyun3d
```
