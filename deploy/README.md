# 单机试用部署与验收

本版限定单主机、本地 SQLite、同一文件系统。仅在专用服务账户和新数据目录中运行。演示数据、初始口令和 seed-demo 均不可带入正式环境。先用模拟名单验收。

## Windows 部署

1. 安装 Python 3.12、依赖及 Caddy 2，按项目 README 建立 .venv。为域名准备 DNS 与 80/443 入站访问，限制本机其他用户访问后端。校内域名无法自动签发证书时，在 Caddyfile 的站点块添加学校提供的 tls 证书和私钥路径。禁止把密钥提交到仓库。
2. 用服务管理器注入 PUBLIC_HOST（仅完整主机名）、HUB_INSTANCE（新建实例绝对目录）、BACKUP_ROOT（独立受限备份盘）、SECRET_KEY（至少 32 字符随机串）、ADMIN_PASSWORD（独立随机初始密码至少 16 字符）。使用新服务环境，不继承开发 DATABASE_URL、UPLOAD_ROOT、TRASH_ROOT、TMP_ROOT 等覆盖项。SECRET_KEY 可用 Python secrets.token_urlsafe(48) 独立生成。HUB_ENV=production 由脚本强制设置。不要在生产运行 start.bat、run.py 或演示初始化。
3. 使用 PowerShell 7 在项目根目录执行 ./deploy/production.ps1 init。后续让服务管理器分别常驻运行 ./deploy/production.ps1 web、proxy、backup、watch，配置开机启动、失败重启和告警日志。每类进程只运行一份。代理进程只需 PUBLIC_HOST，也可直接执行 caddy run --config deploy/Caddyfile --adapter caddyfile。Waitress 只监听回环 5000，Caddy 终止 HTTPS。首次登录即更换管理员密码。已存在的管理员密码不随环境变量改变。
4. 验证 HTTP 转 HTTPS、证书链、登录 Cookie、非代理访问被拒绝、CSRF 拦截和校内网络上传。导入名单时不给初始密码，在班级页核验身份后逐人私发激活码。24 小时内使用，重发旧码失效。不要公开发码。
5. 班级容量 CLASS_QUOTA_MB 默认 10240，统计未撤回的所有历史版本。MIN_FREE_MB 默认 512，低于预留量时拒绝新上传。班级使用率达到 90% 时教师看到告警。watch 每 15 分钟检查，check 可单次检查。回收站仍占磁盘。请额外监测系统临时盘和备份盘，按校方要求确定清理期限。

## 备份、恢复与升级

backup 首次立即执行，此后每 24 小时运行，失败记录错误、15 分钟后重试。保留最近 7 个自动快照，snapshot 手工快照单独保留。备份含数据库、上传目录和回收站，按记录核验未撤回附件。需自行保管密钥、配置和证书，备份目录须启用访问控制及加密。快照复制期间提交会等待写锁，应安排在低峰。暂停大批量导入等管理操作。备份命令不能替代校外异地副本。

在相同生产环境变量下设置 HUB_ENV=production，运行 ./.venv/Scripts/python.exe -m flask --app wsgi:app restore-copy <快照目录> <全新绝对目录>。仅允许新目录。先在隔离环境核对数据库、回执与附件，确认无误后停服，将 HUB_INSTANCE 切换到恢复目录并重启各服务，更新密钥使旧会话失效。保留原目录以便回退。若曾覆盖数据库或上传路径，恢复时也需同步切换。

无须修改旧表。旧 batch 台账不会自动确认。下载后解压核对 manifest.csv，刷新作业页，按压缩包尾部编号确认收齐。未确认批次可重下，若学生已更新或撤回则需要获取最新版本。首次升级可能重新收到历史提交。旧回收站文件仍保留。

试用验收需覆盖两人同内容、多附件、断开重取、重交、撤回、未交名单和恢复演练。单机功能测试不能代替目标服务器的班级峰值负载测试。生产环境交接前核实个人信息保护、上传文件安全检查及日志保留要求。

参考 [Caddy](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy)、[Flask](https://flask.palletsprojects.com/en/stable/deploying/proxy_fix/)、[SQLite](https://www.sqlite.org/backup.html)。
