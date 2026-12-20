# SpatialAI 后端

[返回项目首页与启动步骤](../README.md) · [配置项](app/core/config.py) · [SQL 初始化脚本](sql/) · [测试](tests/)

命令从 `backend/` 执行。配置由 Pydantic Settings 读取，系统环境变量优先于本目录的 `.env`。请为本地演示使用专用数据库和全新的凭据。数据库连接通过 URL 组装，密码包含 `@`、`/` 等保留字符时，应在 `POSTGRES_PASSWORD` 中填入经过 URL 编码的值。

## 从上传到结果

API 默认前缀为 `/api/v1`。大部分成功响应包含 `code`、`message` 与 `data`。登录后的请求在 `Authorization` 头中附带 `Bearer <access_token>`。完整字段可在本地 [Swagger UI](http://127.0.0.1:8000/docs) 查看。

| 步骤 | 接口 | 行为 |
| --- | --- | --- |
| 登录 | `GET /auth/captcha` · `POST /auth/login` | 获得验证码后提交账号、密码、验证码 ID 和验证码。每次尝试后重新获取验证码 |
| 创建上传 | `POST /uploads` | 传入文件名、内容类型和字节数。响应中包含 `upload_id`、`chunk_size` 和 `total_chunks` |
| 写入分片 | `PUT /uploads/{upload_id}/chunks/{chunk_index}` | 编号从 0 开始，以 multipart 表单字段 `file` 串行提交 |
| 续传 | `GET /uploads/{upload_id}` | 检查 `uploaded_chunks`，只补齐缺失部分。若已暂停，先调用 `POST /uploads/{upload_id}/resume` |
| 合并 | `POST /uploads/{upload_id}/complete` | 确认分片完整，流式合并并计算摘要 |
| 提交任务 | `POST /tasks` | 使用已完成上传的公开 ID，保存为 `queued` |
| 跟踪任务 | `GET /tasks/{task_id}` | 查询状态、当前阶段与进度。进度为阶段估计值 |
| 查询结果 | `GET /tasks/{task_id}/result` | 获取结构化结果。仅当 `has_artifact` 为真时才提供文件下载 |
| 下载产物 | `GET /results/{result_id}/download` | 读取本地文件或跳转至对象存储预签名地址 |

创建任务的最小示例中，将 `upl_example` 换成上传接口返回的 ID。可选疾病和 Panel 分别由 `GET /metadata/diseases` 和 `GET /metadata/panels` 提供。

```json
{
  "upload_id": "upl_example",
  "task_type": "spatial_omics_pipeline",
  "parameters": {"disease_code": "lung_cancer"}
}
```

## Worker 与失败恢复

- 运行 `uv run python -m app.scripts.task_worker --once` 可以处理一个待领取的任务。持续处理时去掉 `--once`。
- 任务领取事务只负责选取并锁定记录、更新归属与状态、提交事务。执行阶段单独维护心跳，默认每 10 秒更新一次。心跳失联阈值默认 30 分钟，与单次执行时长无关。
- 有 Worker 继续轮询时，心跳过期的任务会被扫描。默认累计领取 3 次仍失联则标记失败。该机制允许重试，不保证外部执行器只运行一次。
- 运行 `uv run python -m app.scripts.task_runtime_maintenance --once --dry-run` 预览失败目录清理。实际清理前应确认 `PIPELINE_RUNTIME_ROOT` 指向对应计算节点的独立临时目录。
- `app.scripts.wallet_maintenance` 负责清理过期预约、退回冻结积分。它会修改数据库及上传存储，普通演示无需启动。

## 存储与执行器边界

默认 `UPLOAD_DEFAULT_STORAGE_BACKEND=local`。上传片段在 `storage/uploads/chunks/`，合并文件在 `storage/uploads/files/`。合并期间两者可能同时占用磁盘，需预留临时空间。分机部署时可改为 `minio` 并配置两个服务都能访问的存储端点和桶。分片在 API 端本地写入，合并后再上传对象存储。

[执行器接口](app/services/pipeline_executor.py) 定义任务、上传对象、进度回调及结果结构。[注册表](app/services/pipeline_registry.py) 根据任务类型和流水线名称选择执行器。

公开版默认 `AI_PROVIDER=mock`，无需模型或外部脚本。保留的 [适配层](app/services/as_pipeline_executor.py) 展示输入准备、子进程管理、日志解析和产物登记。外部脚本路径默认为空，公开版采用通用的 `--runtime-root` 参数。接入自有执行程序时需核对 `_build_command` 和 `_find_outputs`，也可以实现新的 `PipelineExecutor` 并注册。请仅在服务端配置可信执行程序。
