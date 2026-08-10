# 苏迪 AI 生图助手

苏迪 AI 生图助手是面向电商服装业务的本地 Web 应用，用于完成商品建档、AI 商品分析、模特换装、场景生成、竞品视觉分析、详情页策划、审核下载和成本记录。

当前版本：**V2.3.9**

## 当前功能

- 用户注册、登录、退出和 Session 管理
- 管理员与普通用户权限隔离
- 商品单品与套装建档
- 上衣、下装、内搭及套装整体图分类
- 多参考图上传与商品属性分析
- AI 换装、换场景、改色、模特替换和详情页素材生成
- 火山 Seedream 图片生成与多模型回退
- 阿里云百炼图片生成/分析能力
- 腾讯云 Provider 接口预留（尚未完成真实调用）
- Nano Banana Provider 接口预留
- 异步生成队列及 pending/running/success/failed 状态
- AI 调用日志、成本和积分流水
- 失败任务自动退款
- 图片审核、大图切换查看及 PNG/JPG/WebP 下载
- 竞品多图分析与详情页模板保存
- SQLite 开发数据库和 PostgreSQL 生产迁移工具
- `state.json` 到正式数据库的兼容迁移与回滚基础

## 项目结构

```text
.
├─ server.py                     # 兼容启动入口
├─ backend/
│  ├─ app.py                     # 后端依赖组装
│  ├─ config.py                  # 环境与 Provider 配置
│  ├─ database.py                # SQLite/PostgreSQL 数据库基础
│  ├─ handler.py                 # HTTP 路由适配
│  ├─ api/                       # API 层
│  ├─ models/                    # 数据模型
│  ├─ providers/                 # AI Provider 统一接口
│  ├─ repositories/              # 数据访问层
│  ├─ services/                  # 业务服务层
│  ├─ migrations/                # 数据迁移与核对工具
│  └─ cli/                       # 用户管理命令
├─ public/                       # 前端页面、样式与脚本
├─ .env.example                  # 无密钥的配置模板
└─ README.md
```

`data/`、`logs/`、`.env`、API Key、数据库、用户图片和生成结果均被 `.gitignore` 排除，不会提交到 Git。

## 本地启动

### 环境要求

- Windows 10/11
- Python 3.11 或更高版本

项目后端主要使用 Python 标准库，直接运行：

```powershell
python server.py
```

也可以双击：

```text
启动苏迪AI生图助手.cmd
```

默认访问地址：

```text
http://127.0.0.1:8891
```

## 配置

复制示例配置：

```powershell
Copy-Item .env.example .env
```

然后只在本机 `.env` 中填写所需配置。不要把 `.env` 或任何真实密钥提交到 Git。

主要环境变量：

```text
SUDI_ENV
SUDI_HOST
SUDI_PORT
DATABASE_URL
SUDI_REQUIRE_AUTH
SUDI_ADMIN_PASSWORD

DASHSCOPE_API_KEY
DASHSCOPE_IMAGE_MODEL

ARK_API_KEY
ARK_BASE_URL
SEEDREAM_MODEL
ARK_ANALYSIS_MODEL

TENCENTCLOUD_SECRET_ID
TENCENTCLOUD_SECRET_KEY
TENCENT_COS_BUCKET

NANO_BANANA_API_KEY
```

完整字段及安全的默认值见 `.env.example`。

## 数据库

开发环境默认使用 SQLite：

```text
sqlite:///data/sudi.db
```

旧版 `data/state.json` 保留在本机作为迁移/回滚来源，但不会提交到 GitHub。

手动迁移旧数据：

```powershell
python -m backend.migrations.state_json_to_database
```

SQLite 迁移到 PostgreSQL：

```powershell
python -m backend.migrations.sqlite_to_postgresql "sqlite:///data/sudi.db" "postgresql://user:password@host/database" --confirm
python -m backend.migrations.verify_databases "sqlite:///data/sudi.db" "postgresql://user:password@host/database"
```

正式启用 PostgreSQL 前需要安装对应驱动，并先在测试数据库验证迁移结果。

## 用户管理

可通过命令行管理本地用户：

```powershell
python -m backend.cli.manage_user set-password local-owner
python -m backend.cli.manage_user create operator01 --role user --points 100
```

生产环境建议设置：

```text
SUDI_REQUIRE_AUTH=true
```

## Provider 状态

| Provider | 当前状态 | 用途 |
|---|---|---|
| 阿里云百炼 | 已实现 | 商品分析与图片生成 |
| 火山 Seedream | 已实现 | 多参考图及场景图片生成 |
| 腾讯云 | 接口预留 | 后续接入换装、换背景和清晰化 |
| Nano Banana | 接口预留 | 后续商业模型扩展 |

普通用户不应看到 API Key 或 Provider 配置；这些信息仅由服务端环境变量和管理员页面管理。

## 安全说明

- 不要提交 `.env`、云厂商配置文件或任何真实 API Key。
- 不要提交 `data/`、数据库、日志、用户上传图片或生成结果。
- 密码使用安全哈希保存，Session Cookie 使用 `HttpOnly` 和 `SameSite=Strict`。
- 生产环境应启用 HTTPS、PostgreSQL、对象存储、备份、限流和内容审核。
- 发布前请执行密钥扫描，并复查 Git 暂存区文件。

## 商用前仍需完成

- 腾讯云真实 Provider 接入与自动路由
- 短信/邮箱验证码和反滥用机制
- 云端对象存储和正式任务队列
- 支付、套餐及可核算的积分定价
- 生成结果自动一致性质检
- 完整备份、监控、告警和合规审核

## License

当前仓库未附带开源许可证。未经项目所有者书面许可，不得将代码用于再分发或商业转售。
