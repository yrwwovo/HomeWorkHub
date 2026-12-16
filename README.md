# 作业通 HomeworkHub

**校内试用版**　部署、激活、批次确认、容量和备份请先看 [部署与验收](deploy/README.md)。旧版实验记录仅作历史参考。

面向高校课程的**作业提交与批阅管理平台**。教师建班、导入名单、发布作业；学生上传作业并拿到可核对的提交回执；教师按需打包下载、留痕审计。目标是让“收作业”这件事可追溯、可核对、可复现。

## 解决什么问题

| 痛点 | 机制 |
| --- | --- |
| 邮件/群聊收作业，版本混乱、说不清谁交了什么 | **提交回执**：提交编号、时间、版本号、最终文件名、大小、SHA-256，学生和教师看到的是同一份事实 |
| 教师反复下载、重复批阅已看过的作业 | **下载台账 + 增量打包**：“仅下载新提交”按教师确认的附件记录筛选最新有效版本，并附 `manifest.csv` |
| 学生文件名五花八门，教师手工改名易覆盖 | **命名模板**：教师配置 `{class}_{student_no}_{name}_{assignment}` 等占位符，服务端渲染并落盘；同名冲突自动加 `_v2`，绝不覆盖 |

## 功能

**教师端**
- 班级管理（新建/编辑/归档），学生名单 Excel/CSV 导入（表头校验、逐行报错、预览后确认，可一次性生成初始密码）
- 作业发布（截止时间、迟交开关、扩展名白名单、单文件大小/数量上限、命名模板、多文件 `{index}` 占位）
- 提交总览（已交/未交/迟交统计）、单个提交下载、整班 ZIP 下载、**仅下载新提交**
- 提交记录 Excel 导出、未提交名单导出、下载台账（谁、何时、下了哪份）
- 学生密码重置（生成临时密码，强制首登修改）

**学生端**
- 学号 + 姓名自助激活（设置初始密码；启用激活码时须教师生成 24 小时有效激活码），首登强制改密
- 待办作业列表（含截止倒计时与个人提交状态）
- 上传提交（多文件、版本递增、迟交标记、扩展名/大小/数量校验）
- 提交回执（编号、时间、版本、文件名、大小、SHA-256）
- 下载自己提交的文件核对，截止前撤回（文件移入回收站，记录保留）

**管理员端**
- 用户管理（新建、改角色、启用/停用、重置密码）
- 班级总览、全量审计日志（按人/动作/时间筛选）

**安全与审计**
- Session 登录 + CSRF 全局保护；密码强度校验；登录失败限流锁定
- 角色守卫（教师只能访问自己的班级与作业）；首登强制改密
- 全量审计（登录、建班、导入、发布、提交、撤回、下载、导出、改密、角色变更）
- 上传文件存于 `instance/uploads`（不在 static 下），下载一律经鉴权路由

## 技术栈

Python 3.12 · Flask 3 · SQLAlchemy 2 / Flask-SQLAlchemy · SQLite（WAL）· Jinja2 · Bootstrap 5.3（本地 vendor，离线可用）· openpyxl · pytest

**架构**：模块化单体（blueprint 分层）+ 服务层。`auth / teacher / student / admin` 四个蓝图负责 HTTP 与模板，`services` 承担命名渲染、文件存储、名单导入、报表导出、审计、安全策略；模型层只描述数据与少量领域判断。

```
app/
├── __init__.py        应用工厂、扩展初始化、错误页、请求钩子
├── config.py          配置（上传根目录、大小上限、会话、限流阈值）
├── models.py          User / CourseClass / Student / Enrollment / Assignment
│                      Submission / SubmissionFile / DownloadLog / AuditLog / ImportBatch
├── auth/              登录、登出、改密（含强制首登改密）
├── teacher/           班级、名单导入、作业、下载、导出、台账
├── student/           待办、提交、撤回、回执
├── admin/             用户、班级、审计
├── services/          naming / storage / imports / exports / audit / security
├── templates/         Jinja2 模板（bootstrap 布局）
└── static/            app.css / app.js / vendor
tests/                 67 个 pytest 用例
deploy/                演示实例、Caddy HTTPS 配置、生产脚本与流程校验
docs/                  部署验证记录、测试报告、演示脚本、AI 记录、最新答辩材料（旧版在 docs/历史版本/）
demo_files/            演示用名单 xlsx、示例 PDF/ZIP、错误文件 .exe
tools/                 生成演示文件、实验报告 docx、答辩 PPT 的脚本
```

## 快速开始

```powershell
cd D:\HomeWorkHub
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 初始化数据库（建表 + 创建管理员）
.\.venv\Scripts\python.exe -m flask --app wsgi:app init-db

# 可选：写入演示数据（教师/班级/6 名学生/2 个作业/2 份提交）
.\.venv\Scripts\python.exe -m flask --app wsgi:app seed-demo

# 开发模式
.\.venv\Scripts\python.exe run.py          # http://127.0.0.1:5000

# 生产模式（waitress）
.\.venv\Scripts\python.exe wsgi.py         # http://127.0.0.1:5000

# 演示实例（独立临时库，端口 5055，不触碰 instance/）
.\.venv\Scripts\python.exe deploy\demo.py
```

正式部署与 HTTPS 请按 [deploy/README.md](deploy/README.md) 使用 `deploy/production.ps1` 与 `deploy/Caddyfile`；生产模式禁用 `seed-demo`，并要求独立实例目录、强 `SECRET_KEY`、`PUBLIC_HOST` 与可信代理。

Windows 一键启动：双击 `start.bat`（首次会自动建虚拟环境、装依赖、初始化数据库）。

### 演示账号

| 角色 | 账号 | 密码 |
| --- | --- | --- |
| 管理员 | `admin` | `Admin@2026` |
| 教师 | `t001` | `Teacher@2026` |
| 学生 | `202301001` ~ `202301006` | `Student@2026` |

`seed-demo --reset` 会清空并重建演示数据。正式部署请修改 `ADMIN_PASSWORD` 环境变量与默认密码策略，并更换 `SECRET_KEY`。

## 测试

```powershell
.\.venv\Scripts\python.exe -m pytest -q   # 67 passed
```

覆盖：命名模板渲染与安全校验、文件存储（哈希/冲突/回收站/路径逃逸）、登录与角色守卫、失败锁定、首登改密、学生自助激活、提交版本与回执、迟交判定、撤回、ZIP 全量/增量下载与台账、学生下载核对、名单导入（成功/表头错误/行校验）、管理员权限与审计、三类 Excel 导出；归档班级隔离、非法日期拒绝、XFF/可信代理、全局 IP 限流、上传上限启动校验、WAL、回执 JSON、manifest 核对；以及多附件不遗漏、相同内容不合并、下载中断可重下、激活码、班级配额/磁盘余量、4 会话并发、备份恢复、生产模式 HTTPS 约束。

## 关键设计

- **回执即事实**：`submission_files.sha256` 在流式写盘时计算，回执中的哈希与磁盘文件一致，可用于事后核对。
- **版本化提交**：同一学生同一作业每次提交 `version + 1`，历史版本保留；同名文件在版本目录内冲突时加 `_v2/_v3`。
- **增量确认**：每个附件独立记账。下载解压后刷新作业页，按文件名末尾编号确认收齐，才会排除对应附件。中断可重下，更新或撤回后按当前有效版本重新打包。
- **命名模板**：支持 `{class} {class_code} {student_no} {name} {assignment} {date} {version} {index}`；必须含 `{student_no}`；字符清洗、长度截断、Windows 保留名规避、禁止路径分隔符。
- **软删除**：撤回只改状态并移文件到 `instance/trash/yyyy-mm/`，台账与审计仍可追溯。
- **审计不落空**：关键动作统一走 `audit.log_action`，记录操作人、角色、目标、IP、UA、细节 JSON。

## 并发与可靠性（本轮加固）

- SQLite 使用 **WAL + busy_timeout=5000ms + synchronous=NORMAL**，`flask db-info` 可直接查看实际生效的 PRAGMA。
- 本机基准（8 线程 × 60 次短事务，单机单盘，仅用于同机对比）：

  | 模式 | commit/s | p50 | p95 | 冲突 |
  | --- | ---: | ---: | ---: | ---: |
  | WAL + NORMAL | 2615 | 0.05 ms | 0.13 ms | 0 |
  | WAL + FULL | 1567 | 0.35 ms | 0.60 ms | 0 |
  | DELETE + FULL | 347 | 2.21 ms | 3.15 ms | 0 |

  WAL+FULL 约为 DELETE+FULL 的 **4.5 倍**；文件落盘（5MB × 18，fsync）约 **1455 MB/s**。
  完整方法与机器信息见 `docs/答辩数据.md`，不要把本机数字外推为生产结论。
- 上传：单文件 ≤25MB、一次 1–5 个，请求体总上限 127MB（启动时校验，配小会拒绝启动），避免“单文件放行、总量打爆内存”。
- 登录：同时有“用户名+IP”与“来源 IP”两级滑动窗口，内存计数只对当前进程有效，多 worker 需换 Redis。

## 已知限制与取舍

- 数据库用 `flask init-db` + `db.create_all()` 建表，**未引入 Alembic/Flask-Migrate**（单人课程项目，改表结构需手动处理）。
- SQLite 仍是单机单写者，压测只证明本机 WAL 相对 DELETE 的差距，不等于多实例/多盘生产容量。
- 大文件走 Flask 请求体（单文件 25MB、最多 5 个），未接对象存储/分片上传，断点续传不支持。
- 邮件通知、在线批阅打分、学生互评不在本期范围。
- 未安装到学校服务器，未使用真实学生数据；现有验证均在本机 Windows（含 Caddy 本机 HTTPS），未做长期定时运行、整班网络压力或故障切换。
- 备份默认写本机目录，未做异地备份；文件魔数/病毒扫描、多机高可用不在当前实现内。
- `seed-demo` 仅用于开发演示；生产模式禁用，演示请用 `deploy/demo.py` 的临时实例。

## 文档

- [deploy/README.md](deploy/README.md)：激活、演示实例、备份恢复、HTTPS、生产脚本与已知边界
- `docs/部署验证记录.md`：2026-12-16 部署验证的实测结果与未验证范围
- `docs/architecture.md`：模块划分、数据模型、提交流程、命名与收件确认、运维命令
- `docs/测试报告.md`：67 个用例、安全测试、部署验证 V1–V10、18 条缺陷记录
- `docs/演示脚本.md`：配合 13 页 PPT 的现场演示时间轴、备用方案与禁忌
- `docs/答辩数据.md`：WAL/落盘基准的机器信息、方法、结果与不可外推的边界
- `docs/需求追溯矩阵.md`：需求 → 实现 → 验证的对应关系（含主动增强 E1–E5）
- `docs/AI使用记录.md`：提示词记录、采纳/修改/否定判断（含部署验证轮）
- `docs/AI对话记录_完整版.md`：13 轮完整对话（提示词原文、反馈摘要、我的修改与证据）
- `docs/答辩PPT_作业通HomeworkHub_终版.pptx`：13 页答辩 PPT（最新版，校徽 + 学校 VI）
- `docs/答辩演讲稿.docx` / `.pdf`：10 分 40 秒讲稿（最新版，含动作提示与兜底）
- `docs/实验报告_作业通HomeworkHub.docx` / `.pdf`：课程设计实验报告（28 页，最新版）
- `docs/历史版本/`：旧版 57 用例口径的材料（14/16 页 PPT、旧讲稿、旧报告、旧手工清单）
- `docs/ai-screenshots/`：实际站点截图（登录、班级、回执等）
- `demo_files/README.md`：演示文件与演示顺序

最新答辩材料（2026-12-16）以“按附件确认收件”的部署验证版为准；旧版材料只作历史留存，不再作为口径依据。
