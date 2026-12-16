# 架构说明

## 1. 分层

```
HTTP 请求
  └─ Blueprint（auth / teacher / student / admin）  ← 鉴权装饰器、表单校验、flash、模板渲染
       └─ Service（naming / storage / imports / exports / audit / security）  ← 纯业务，不依赖 request
            └─ Model（SQLAlchemy）  ← 数据结构 + 少量领域判定
```

- 蓝图只做“取参数 → 校验 → 调服务 → 落库 → 返回”，不写文件 IO、不拼 SQL。
- 服务层可单测（`tests/test_naming.py`、`tests/test_storage.py` 直接调用，不经过 HTTP）。
- 应用工厂 `create_app(config)` 支持传入测试配置，测试使用内存 SQLite 与临时上传目录。

## 2. 数据模型

| 表 | 关键字段 | 说明 |
| --- | --- | --- |
| users | username、password_hash、role、auth_version、must_change_password、is_active | 三种角色共用；`auth_version` 用于强制下线 |
| classes | name、code(唯一)、teacher_id、is_archived | 班级归属教师 |
| students | student_no(唯一)、name、user_id | 学生档案与账号一一对应 |
| enrollments | class_id + student_id(唯一) | 多对多选课关系 |
| assignments | class_id、title、deadline、allow_late、allowed_exts、max_size_mb、max_files、naming_template、folder_name、status | draft/published/closed |
| submissions | assignment_id + student_id + version(唯一)、status、is_late、content_hash、submitted_at、deleted_at | 每次提交一条，撤回是 status=deleted |
| submission_files | submission_id、original_name、stored_name、relative_path、ext、size_bytes、sha256 | 一份提交可多文件 |
| download_logs | teacher_id、assignment_id、submission_id、file_id、batch_id、kind | 单文件下载 kind=single；打包 kind=batch |
| audit_logs | actor_user_id、actor_role、action、target_type、target_id、detail_json、ip、user_agent | 全量操作留痕 |
| import_batches | class_id、teacher_id、filename、total/valid/invalid_rows | 导入批次统计 |

时间统一以 **naive UTC** 入库，展示时经 `app.utils.to_local` 转 `Asia/Shanghai`；模板过滤器 `localtime`。

## 3. 提交流程

1. 学生进入作业详情 → 表单 POST `/student/assignments/<id>/submit`（multipart）。
2. 校验：作业已发布、截止/迟交策略（`Assignment.accepts_submission()`）、文件数量、扩展名白名单、单文件大小；空文件拒绝。
3. `version = 该学生该作业最大版本 + 1`。
4. 命名：`naming.build_context(class, student, assignment, version, index)` 构造 8 个占位符 → `build_stored_name(template, context, ext)` 渲染并清洗；多文件时 `{index}` 从 01 递增。
5. 存储：`storage.save_upload` 流式写 `TMP_ROOT`（1MB 分块，同时计算 SHA-256），再 `os.replace` 原子移动到 `UPLOAD_ROOT/<班级>/<作业目录>/`；目标已存在则加 `_v2`。
6. 落库 `Submission` + `SubmissionFile`，`content_hash = sha256(各文件 sha256 顺序拼接)`，写审计 `SUBMISSION_CREATE`。
7. 回执页从数据库读回同一批字段展示，因此回执与磁盘文件可交叉核对。

**撤回**：仅截止前允许；文件 `move_to_trash` 到 `instance/trash/yyyy-mm/`，提交状态置 deleted，`deleted_at` 记录时间，历史保留。

## 4. 下载、台账与收件确认

- 单文件：`/teacher/submissions/<id>/download` → `send_file`，写 `download_logs(kind=single)`。
- 整班打包：`/teacher/assignments/<id>/download?mode=all|new`
  - 取该作业所有学生的**最新有效版本**（`status=submitted`）。
  - `mode=new`：排除该教师已确认收齐的附件，打包其余最新有效附件；没有可打包内容时 flash 提示并跳回。更新版本或撤回转 deleted 后，按当前有效版本重新参与打包。
  - ZIP 内路径 `<班级代码>/<作业目录>/<最终文件名>`，附 `manifest.csv`（UTF-8 BOM，Excel 直接打开不乱码）；压缩包文件名末尾带批次编号（`batch_id` 前 8 位）。
  - 记账：每个附件写一行 `download_logs(batch_id, kind="pending")`；教师打开 ZIP 核对后，在作业详情点“确认收齐”（`POST /teacher/assignments/<id>/received/<batch>`），该批附件改为 `kind="received"`，之后增量才排除；确认前可重新下载本批。
- 台账页 `/teacher/assignments/<id>/download-log` 按时间倒序展示该作业的下载记录（谁、何时、单文件、待确认批次、已确认批次）。
- 在线核对：`/student/submissions/<id>/files/<fid>/preview` 与 `/teacher/submissions/<id>?file_id=` 只对 PDF / 图片 / 纯文本做内联响应（`nosniff`、`no-store`），写审计 `FILE_PREVIEW` 但不写 `download_logs`；学生只能看自己的提交，教师只能看自己作业的最新有效提交，越权一律 404、白名单外 415。教师作业页另展示提交进度与未交名单，支持复制催交文案（不自动发送）。

## 5. 名单导入

1. 上传 `.xlsx/.csv` → `imports.parse_student_file`：表头必须含「学号」「姓名」，跳过全空行，最多 2000 行；CSV 自动尝试 UTF-8-BOM / GB18030。
2. `validate_rows` 逐行校验（学号非空、姓名非空、学号格式、文件内重号），返回合法行与错误行。
3. 预览页展示合法/错误明细；确认时把合法行写入临时 JSON（`TMP_ROOT/imports/<token>.json`，2 小时过期），POST 确认后 `confirm_import`：
   - 新学号 → 建 `User`（无密码、`must_change_password=True`）+ `Student`；可选生成 10 位临时密码一次性展示。
   - 已存在学生 → 复用档案，按姓名差异提示“将更新姓名”。
   - 建立 `Enrollment`，已入班则跳过；整个确认在一个事务内提交。

## 6. 安全设计

- 密码：Werkzeug scrypt；强度 8–20 位、大小写+数字、不含空白、不等于学号/姓名。
- 登录限流：进程内按 `(username, ip)` 计数，超过 `LOGIN_MAX_FAILURES` 锁定 15 分钟；另设来源 IP 滑动窗口（默认 30 次/5 分钟）。只有 `TRUSTED_PROXIES` 内的代理才采信 `X-Forwarded-For`，并从右向左取首个非代理地址。
- 会话：HttpOnly、SameSite=Lax、8 小时；`auth_version` 变更（改密/停用/重置）后旧会话立即失效（before_request 校验）。
- 首登强制改密：`must_change_password` 用户仅可访问改密/登出/静态资源。
- 越权：`guards.role_required` + `owned_class_or_404/owned_assignment_or_404`，教师只能操作自己的班级。
- 上传：存于 `instance/uploads`，不暴露为静态目录；路径经 `resolve_under` 防逃逸；扩展名白名单；文件名清洗；单文件 25MB、最多 5 个、请求体总上限 127MB；提交前检查班级配额与磁盘余量。
- 响应头：`X-Content-Type-Options: nosniff`、`X-Frame-Options: SAMEORIGIN`、`Referrer-Policy`。
- CSRF：全局 `CSRFProtect`，所有表单带 `csrf_token()`；登出也用 POST。
- 生产模式：强制独立实例目录、48 位以上 `SECRET_KEY`、`PUBLIC_HOST`、可信代理与 HTTPS 反代校验、`SESSION_COOKIE_SECURE`、HSTS、可信主机；禁用 `seed-demo`。
- 并发：写事务串行化（`operations.serialized`），版本唯一约束兜底；冲突重试失败返回 503。

## 7. 运维与部署

- `deploy/demo.py`：临时实例演示入口（端口 5055），不触碰 `instance/` 数据。
- `deploy/production.ps1`：`init / check / snapshot`；`deploy/Caddyfile` 提供 HTTPS 反代示例。
- `app/cli.py`：`init-db`、`create-teacher`、`db-info`、`backup`、`restore-copy`、`backup-loop`、`storage-check`、`storage-watch`；生产模式不注册 `seed-demo`。
- 激活码：教师按学生生成，24 小时有效，重发即作废旧码；开启 `REQUIRE_ACTIVATION` 或生产模式时，学生自助设置密码必须提供激活码。

## 8. 测试策略

- 单元：命名模板（合法/非法/路径逃逸/截断）、存储（哈希、冲突、回收站、空文件、越界路径）。
- 集成：登录成功/失败/锁定、角色 403、首登改密拦截、提交版本与回执、迟交、撤回、全量/增量 ZIP 与台账、收件确认与重下、多附件、相同内容、名单导入三类场景、激活码、配额、并发、备份恢复、生产 HTTPS 约束。
- 冒烟：三角色主要页面渲染 + 关键 POST（提交、下载、导出）；部署脚本见 `deploy/verify_flow.py`。
- 运行：`.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider --tb=short -o addopts= -q`（73 passed）。
