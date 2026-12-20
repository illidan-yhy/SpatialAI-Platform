# SpatialAI · 空间组学分析平台

把大幅病理影像的上传、分析任务调度和结果查询放到同一个 Web 应用中。用户提交任务后即可离开页面，随后在任务中心查看排队状态、执行阶段和历史结果。

**本地演示无需 GPU。** 公开版默认使用本地文件存储和 Mock 执行器。文件分片、数据库读写、Worker 领取任务和结果登记都会实际执行。模拟任务返回带有 `provider: "mock"` 标记的 JSON，不生成 H5AD 文件，也不提供医学判断。请使用合成或无敏感信息的测试图片。



## 主要功能

- **大文件上传**　记录已成功写入的分片编号，支持暂停、续传与缺片检查。合并时逐块计算 SHA-256，客户端提供原始摘要时执行比对。默认单文件上限 6 GiB，分片大小 8 MiB，读写块大小 1 MiB。
- **独立任务调度**　FastAPI 将任务写入 PostgreSQL 后返回任务 ID。Worker 使用 `FOR UPDATE SKIP LOCKED` 并发领取，提交领取事务后再执行长任务。排队任务可以取消。
- **中断恢复**　独立心跳线程维护运行状态。Worker 扫描心跳过期的任务，在领取次数未达上限时重新排队。执行器直接报错则记录失败，便于排查。
- **用户与积分**　提供验证码登录、JWT 认证、管理员账户管理和任务监控。普通用户创建上传时冻结积分，分析成功后结算，取消或最终失败时退回。
- **文件管理**　支持本地存储及可选 MinIO 对象存储。维护脚本可按保留时间清理失败任务的临时文件。

## 系统结构



前端使用 Vue 3、Pinia、Element Plus 和 Vite。后端使用 FastAPI、Pydantic、同步 SQLAlchemy 和 psycopg。API 与 Worker 分进程运行，共用 PostgreSQL，默认从同一工作目录访问上传文件。

## 快速启动

下面的命令按 Windows PowerShell 编写。准备 Python 3.12、uv、Node.js 22.18+ 或 24.12+、npm 以及运行中的 PostgreSQL。请确保 `createdb` 和 `psql` 在 PATH 中。首次启动使用独立空库，避免连接现有业务数据库。

### 1. 初始化后端

在项目根目录打开终端。

```powershell
Set-Location backend
uv sync --locked
Copy-Item .env.example .env
uv run python -c "import secrets; print(secrets.token_hex(32))"
```

将最后一条命令的输出填入 `.env` 的 `SECRET_KEY`，再填写本机 PostgreSQL 用户和密码。仅首次创建 `.env` 时执行复制。如果数据库主机、端口或用户名与示例不同，请同步调整以下命令。

```powershell
createdb -h 127.0.0.1 -p 5432 -U postgres spatialai_demo
$sqlFiles = Get-ChildItem -LiteralPath ./sql -Filter '*.sql' | Sort-Object Name
foreach ($file in $sqlFiles) {
    psql -h 127.0.0.1 -p 5432 -U postgres -d spatialai_demo -v ON_ERROR_STOP=1 -f $file.FullName
    if ($LASTEXITCODE -ne 0) { throw $file.Name }
}
uv run python -m app.scripts.create_admin
```

按提示设置管理员 `admin` 的密码。该命令也可以更新同名管理员。六份 SQL 按文件名前缀依次执行，已有数据库请先检查表结构，避免重复初始化。

### 2. 启动三个进程

每个终端都从项目根目录开始。API 和 Worker 必须使用同一份后端配置。停止进程可按 `Ctrl+C`。

**终端 A · API**

```powershell
Set-Location backend
uv run python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**终端 B · Worker**

```powershell
Set-Location backend
uv run python -m app.scripts.task_worker
```

**终端 C · 前端**

```powershell
Set-Location frontend
npm ci
npm run dev
```

访问 [Web 应用](http://localhost:5173)、[API 文档](http://127.0.0.1:8000/docs) 或 [健康检查](http://127.0.0.1:8000/health)。Vite 将 `/api` 和 `/health` 代理到本机 8000 端口。

## 演示流程

1. 使用刚创建的管理员、密码和页面验证码登录。管理员免积分，演示时无需充值。
2. 在「空间组学分析」中选择一张测试图片，例如 PNG 或 TIFF。上传完成后，选择一个肿瘤类型，检测 Panel 可沿用默认配置。
3. 提交分析，在「任务中心」或「历史记录」查看状态和模拟结果。若要观察排队过程，可先暂停 Worker，提交任务后再启动它。
4. 想验证断点续传时，选择一张大于默认分片大小的图像，上传途中暂停，再用同一文件继续。

Mock 任务成功时，结果接口中的 `has_artifact` 为 `false`，页面不显示 H5AD 下载按钮。`/health` 只反映 API 进程能否响应，排队时间过长时还应检查 Worker、数据库和存储配置。

## 代码导读

| 关注点        | 入口                                                                                                                                                     |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 分片进度、暂停和续传 | [前端上传状态](frontend/src/stores/uploads.ts) · [上传服务](backend/app/services/upload_service.py) · [流式存储](backend/app/services/local_file_storage_service.py) |
| 任务创建与并发控制  | [任务服务](backend/app/services/task_service.py) · [任务仓储](backend/app/repositories/task_repository.py)                                                     |
| 领取、心跳、异常处理 | [Worker](backend/app/services/task_worker_service.py) · [服务端执行器接口](backend/app/services/pipeline_executor.py)                                          |
| 从前端提交到查询结果 | [分析页面](frontend/src/views/process/ProcessView.vue) · [结果服务](backend/app/services/result_service.py)                                                    |
| 积分冻结与退款    | [积分服务](backend/app/services/wallet_service.py) · [测试](backend/tests/test_wallet_service.py)                                                            |

## 运行测试

后端配置好 `.env` 后，在 `backend/` 执行：

```powershell
uv run python -m unittest discover -s tests
```

前端安装依赖后，在 `frontend/` 执行：

```powershell
node --test tests/*.mjs
npm run build
```

## 项目范围

这里提供 Web 前端、后端业务服务、任务执行器适配层、建表 SQL 与测试。模型训练、实际推理脚本、模型权重、原始影像、科研产物及内部部署配置均不随源码分发。真实计算环境需要另行提供执行程序，并核对命令参数、依赖及输出格式。
