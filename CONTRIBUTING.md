# 贡献指南

感谢你愿意改进「资讯头条」！下面是参与开发的约定。

## 开发环境

~~~bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # 设置 DJANGO_DEBUG=True、DJANGO_SECRET_KEY
python manage.py migrate
python manage.py runserver
~~~

## 提交前

1. 先开 Issue 说明要解决的问题（较大改动请先讨论方案）。
2. 从 `main⟫ 拉分支：`feat/xxx⟫、`fix/xxx⟫、`docs/xxx⟫。
3. 跑测试：

   ~~~bash
   python manage.py check
   python manage.py test --settings=config.settings_test
   ~~~

4. 如果你改了模型：本仓库**包含迁移文件**，请在本地用 `python manage.py makemigrations <app>⟫ 生成后一并提交；**不要在服务器上执行 makemigrations**。
5. 不要提交：`.env⟫ / `.env.cos⟫ / `.secret_key⟫ / 数据库备份 / 上传的媒体 / 生产数据。

## 代码约定

- Python：PEP 8 风格，4 空格缩进；尽量沿用现有命名与结构。
- 模板：Django 模板标签，缩进 2 空格；新页面样式优先放到 `static/css/reader.css⟫ 或 `pages.css⟫。
- JS：原生 ES5 风格（IIFE），不引入构建工具。
- 提交信息：建议 [Conventional Commits](https://www.conventionalcommits.org/)，如
  `feat(console): ...⟫、`fix(reader): ...⟫、`docs: ...⟫。
- 新增接口：请沿用现有 DRF 的权限（默认 `IsAuthenticated⟫，公开接口显式 `AllowAny⟫）和 json 响应格式。
- 安全相关改动（权限、限流、净化、上传校验）请在 PR 描述中说明。

## Pull Request

- PR 要说明：改了什么、为什么、如何验证（命令 / 截图）。
- 测试全绿；如 UI 有变化请附截图。
- 不要顺手改无关文件；一次 PR 只做一件事。

## 报告问题

- Bug：使用 Issue 模板，提供复现步骤、环境（Python / Django / 数据库）、错误日志。
- 安全漏洞：**不要公开开 Issue**，见 [SECURITY.md](SECURITY.md)。
- 功能建议：说明使用场景与期望行为。

## 行为准则

参与本项目即表示同意遵守 [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)。
