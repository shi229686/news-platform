# 功能说明

本文档描述各模块的**实际行为与数据规则**，与源码（`news/views.py⟫、`console/views.py⟫、模板）保持一致。

## 1. 角色

| 角色 | 说明 |
| --- | --- |
| 游客 | 浏览首页 / 所有资讯 / 详情 / 留言广场 / 资料书架；可看公告、点赞（按访客标识）、举报（需登录？见接口） |
| 登录用户 | 以上 + 投稿、评论 / 回复、留言广场发帖、个人中心、通知 |
| staff 管理员 | 以上 + 运营控制台 `/console/⟫ + Django Admin `/admin/⟫ |

## 2. 读者端

### 2.1 首页 `/⟫

数据由 `news/views.py::index_view⟫ 计算，规则如下：

| 模块 | 选取规则 |
| --- | --- |
| **Hero 轮播** | `is_pinned=True⟫ 且已通过 / 已到发布时间的资讯，按 `created_at⟫ 倒序取前 **4** 篇。没有置顶 → 最新 1 篇（静态，不轮播）；只有 1 篇 → 静态 |
| **今日推荐** | `is_hot=True⟫ 优先；不足 3 条按最新补齐；**排除已在 Hero 出现的文章** |
| **最新资讯** | 最新 8 条；右上「最新发布 / 最热」（`?sort=latest|popular⟫）切换 |
| **热门榜** | `view_count⟫ 倒序前 5 |
| **资料书架** | `Book.is_published=True, is_featured=True⟫，按 sort_order 取 3 |
| **侧栏小轮播** | `Banner.is_active=True⟫，按 `sort_order, -created_at⟫；图片来自 `banner.image⟫（轮播图由 Admin 的 Banner 管理）。**点击不跳转** |
| 摘要 | 正文 strip HTML 后前 90 字（附省略号）——模板变量 `excerpt_text⟫ |
| 阅读时长 | `max(1, round(字数 / 400))⟫ 分钟 |
| 分类 kicker | 文章的第一个分类 |

Hero 轮播交互：6 秒自动切换；右下角圆点；桌面左右箭头；移动端左右滑动；鼠标悬停暂停；页面隐藏时暂停；遵循 `prefers-reduced-motion⟫；只有 1 张时不显示圆点 / 箭头。

侧栏小轮播：5 秒自动切换 + 圆点 + 悬停暂停；位于右侧栏最上方（轮播图 → 热门榜 → 资料书架）。

### 2.2 所有资讯 `/all-news/⟫

- 筛选：`q⟫（标题 / 正文）、`category⟫、`period⟫（事件年代，`ERA_CHOICES⟫）、`tag⟫、`collection⟫。分类、年代为 chip 行；标签 / 合集在「更多筛选」里。
- 排序：`sort=latest|popular⟫，`order=desc|asc⟫。
  - 默认 `latest & desc⟫：按发布时间倒序（**纯时间序，置顶不再强制靠前**）。
  - 再点一次当前 chip 切换正序 / 逆序（↑ / ↓ 提示）。
  - `popular⟫ 按 `view_count⟫ 排，同样支持正序 / 逆序。
- 分页：每页 15 条；筛选链接用 Django `{% querystring %}⟫ 保留其它条件。
- 只展示 `status=approved⟫ 且（`scheduled_at⟫ 为空或已到期）的文章。

### 2.3 资讯详情 `/news/<id>/⟫

- 正文经 `{% sanitize %}⟫（bleach 白名单）：白名单标签、属性、CSS 属性；iframe 仅允许 Bilibili / YouTube / Vimeo；防 XSS。
- 封面、`cover_images⟫ 图集、`video_url⟫ 视频。
- 作者 / 时间 / 浏览 / 点赞 / 分类 / 事件年代（`event_year⟫ / `event_period⟫）/ 标签链接。
- **正文字号**：小 / 中 / 大（15 / 18 / 21px），选中值存 `localStorage⟫（键 `rmws_font_size⟫）。
- 点赞（`/api/news/<id>/like/⟫）、举报（需登录）。
- 相关推荐（同分类 / 标签 / 合集）。
- 评论区：发评论、回复、点赞、删除（本人或 staff）、删除、置顶（staff）；登录提示。
- 浏览计数在服务端渲染时累加一次，不再重复 POST。

### 2.4 留言广场 `/forum/⟫

- 登录后发留言（`textarea⟫，可展开表单）；留言列表通过 `forum⟫ 相关 API 加载与提交。
- 支持回复、点赞、排序「最新 / 最热」、双列 / 单列布局切换、展开全文。
- 管理员可删除 / 置顶。

### 2.5 资料书架 `/books/⟫

- 精选（`is_featured⟫）与全部资料两种视图；搜索（书名 / 作者）；按 `BookCategory⟫ 分类。
- 卡片显示封面、书名、作者、分类、浏览 / 册数。
- `books/series/<id>/⟫ 丛书页：分册列表、卷序、整包下载链接、提取码。
- 书籍详情：简介、封面、来源、提取码、下载按钮（站内文件 / 外链）、下载次数、浏览量。
- 管理员 `books/manage/⟫ 页面可新增 / 编辑 / 删除书籍与丛书（控制台书籍页也复用）。

### 2.6 投稿 `/submit/⟫

- 富文本编辑器（`static/js/rich-editor.js⟫）：标题、正文、封面 URL / 上传、视频 URL、分类 / 标签 / 合集、事件年代、事件年份、定时发布时间。
- 保存草稿（`pending⟫）或提交；审核（Django Admin / 控制台待办）通过后状态 `approved⟫。
- 「我的投稿」显示审核状态（待审 / 已通过 / 已驳回 / 已下线）；被驳回显示 `reject_reason⟫，可编辑重新提交。
- 草稿与审核的规则由 news 接口与视图实现。

### 2.7 个人中心

`/user/profile/⟫（资料 / 头像 / 修改密码）、`/user/posts/⟫（我的投稿）、`/user/comments/⟫（我的留言）、`/user/history/⟫（浏览历史，可单删 / 清空）、`/user/notifications/⟫（系统通知）、`/user/reports/⟫（我的举报）。

### 2.8 登录 / 注册 / 找回密码

`/login/⟫ `/register/⟫ `/forgot-password/⟫ `/logout/⟫；注册与找回密码使用邮箱验证码（有尝试次数与一次性消费限制）。

### 2.9 其他

- 全站公告弹窗（`Announcement⟫，active）。
- 友情链接 `/links/⟫。
- 顶部搜索框 → `/all-news/?q=…⟫。
- 移动端底部 Tab：首页 / 资讯 / 书架 / 留言 / 我的。
- PWA：`static/manifest.json⟫、`static/js/sw.js⟫。
- 页脚备案号：由 `ICP_BEIAN⟫ / `POLICE_BEIAN⟫ 环境变量控制，留空不显示。

## 3. 运营控制台 `/console/⟫

只有 `is_staff⟫ 用户可访问（`@staff_required⟫）。

| 页面 | 能力 |
| --- | --- |
| 总览 | 待审资讯、评论、举报、用户数等统计卡片 |
| 待办 `inbox/⟫ | 资讯 / 评论 / 举报队列，执行通过 / 驳回 / 删除等 |
| 资讯 `news/⟫ | 见下 |
| 书籍 | 快速上架 / 推荐切换（`api/books/<id>/toggle/⟫）与进入书籍管理 |
| 用户 | 用户列表、搜索、状态（禁言 / 封号等） |
| 分类·标签·合集 | 增删改、排序 |
| 素材库 | 跳转 Admin 媒体库 `/admin/media-library/⟫ |
| 设置 | 公告、轮播图、敏感词、友链、日志等低频设置入口 |

### 3.1 资讯列表筛选与快捷操作

- 状态 chips：全部 / 已通过 / 待审 / 已驳回 / 已下线（带数量）。
- 标记 chips：不按标记 / 置顶 N / 热门 N。
- 下拉筛选：分类 / 标签 / 合集。
- 搜索：标题 / 作者 / **编号**（输入数字即按 `pk⟫ 命中）。
- 排序 chips：最新 / 最近更新 / 浏览最多；**再次点击当前 chip 切换正序 / 逆序**；表头「浏览」「创建时间」同样可点击切换。
- 行内「置顶」「热门」按钮：点击立即切换（调用 `api/news/bulk/⟫），保留滚动位置。
- 批量条：勾选后 通过 / 下线 / 置顶。
- 点「编辑」带 `?next=…⟫，编辑保存 / 返回后回到同一筛选列表。
- 筛选 / 翻页用 `{% querystring %}⟫ 保留条件。

### 3.2 资讯编辑

标题、富文本正文（`rich-editor.js⟫）、封面、视频、定时发布、分类 / 标签 / 合集、置顶、热门、状态；保存 / 发布走 `api/news/save/⟫。

## 4. 状态与数据约定

- `News.status⟫：`pending⟫ 待审核、`approved⟫ 已通过、`rejected⟫ 已驳回、`offline⟫ 已下线。
- `News.scheduled_at⟫ 在未来时，前台列表不显示。
- `Comment⟫ 有审核状态（pending / approved / rejected）与 `is_pinned⟫。
- `Report⟫：`pending⟫ / `resolved⟫ / `dismissed⟫，可填写 `feedback⟫。
- 操作日志 `OperationLog⟫ 记录主要管理动作；可由 Admin 查看。

## 5. 编辑器上传与媒体

- 图片上传接口 `api/upload/image/⟫：校验类型 / 大小后保存到媒体存储（本地或 COS）。
- Admin 媒体库 `/admin/media-library/⟫ 可浏览图片并复制 URL。
- 可选腾讯云 COS：`COS_*⟫ 环境变量或 `.env.cos⟫；未配置自动回退本地 `media/⟫。
- 迁移命令：`python manage.py migrate_media_to_cos⟫（手动执行）。

## 6. 维护命令

| 命令 | 作用 |
| --- | --- |
| `python manage.py cleanup_view_logs⟫ | 清理过期浏览日志（建议 cron 每天） |
| `python manage.py seed_sensitive_words⟫ | 写入默认敏感词 |
| `python manage.py migrate_media_to_cos⟫ | 把本地媒体迁移到 COS |
| `python manage.py test --settings=config.settings_test⟫ | 测试（61 项） |
