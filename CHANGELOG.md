# 更新日志

本项目遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/) 与 [语义化版本](https://semver.org/lang/zh-CN/)。

## [1.0.0] - 2026-12-18

首个公开的开源版本（不含任何生产数据）。

### Added

- **读者端**：全新首页（Hero 置顶轮播、今日推荐、最新资讯、热门榜、资料书架、侧栏小轮播）
- **所有资讯**：关键词搜索、分类 / 年代 / 标签 / 合集筛选、最新发布 / 最热排序（可切换正序 / 逆序）、分页
- **文章详情**：净化富文本、图集 / 视频、相关推荐、点赞、举报、评论与回复、正文字号三档
- **留言广场**：发帖、回复、点赞、最新 / 最热、单双列布局
- **资料书架**：精选 / 全部、搜索、分类、丛书、分册、下载
- **投稿**：富文本编辑器、草稿 / 审核状态、被驳回重提
- **个人中心**：投稿、留言、历史、通知、举报、资料与密码
- **账号**：邮箱验证码注册、登录、找回密码
- **运营控制台** `/console/⟫：总览、待办、资讯 / 书籍 / 用户 / 分类管理、素材库
- 资讯列表**多维筛选**（分类 / 标签 / 合集 / 置顶 / 热门 / 编号搜索）、**正序逆序**、行内「置顶 / 热门」快捷切换、编辑后返回原筛选
- REST API：JWT + Session 认证、全局 / 视图级限流
- 内容安全：HTML 净化（bleach + CSS 白名单 + iframe 白名单）、敏感词、上传校验
- 生产配置：Gunicorn gthread、Nginx、systemd、logrotate、cron、可选 COS/CDN
- 测试：61 个测试（SQLite 内存 + LocMemCache）
- 文档：README、FEATURES、ARCHITECTURE、API、DEPLOYMENT、CONTRIBUTING、SECURITY、CODE_OF_CONDUCT
- CI：GitHub Actions

### 开源打包说明

- 已移除生产数据备份、私有资料文本、运行日志、上传媒体、虚拟环境与数据库。
- 已移除部署相关的真实域名 / IP / 备案号；`SITE_NAME⟫ / `ICP_BEIAN⟫ / `POLICE_BEIAN⟫ / `CDN_DOMAIN⟫ 改为环境变量配置。
- 本地无 Redis 时自动使用 LocMemCache。
- 如使用以下历史版本分支，请以本仓库为准：无。
