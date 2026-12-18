# 安全策略

## 支持的版本

| 版本 | 是否支持 |
| --- | --- |
| `main⟫ / 最新 release | ✅ |
| 更早的发布 | ❌ |

## 报告漏洞

请**不要**在公开 Issue 里披露安全问题。请使用 GitHub 的
[私密漏洞报告](https://docs.github.com/zh/code-security/security-advisories/guidance-on-reporting-and-writing-information-about-vulnerabilities/privately-reporting-a-security-vulnerability)
功能，或发送邮件到 `security@example.com⟫（请替换为维护者邮箱）。

请在报告中尽量包括：

- 漏洞描述、影响范围、严重程度
- 复现步骤 / PoC（如可能）
- 受影响的版本或 commit、修复建议

我们会尽快回复并协调修复与披露。

## 范围

本项目关注以下方面：

- 认证 / 授权绕过、越权访问（含 `/console/⟫ 与 `/admin/⟫）
- 富文本 XSS / HTML 注入、存储型或反射型 XSS
- CSRF、SSRF、SQL 注入、命令注入
- 文件上传 / 媒体库 / 下载接口的安全问题
- 限流、验证码、用户枚举、敏感信息泄露

## 已内建的安全措施（供审计参考）

- 富文本服务端 `bleach⟫ 白名单净化；CSS 属性白名单；iframe 仅白名单域名
- DRF 默认权限 `IsAuthenticated⟫；控制台 `staff_required⟫
- 全局与视图级限流；验证码次数限制、一次性消费
- Session Cookie Secure / HttpOnly / SameSite、HSTS、X-Frame-Options、nosniff
- 上传与图片校验；敏感词中间件；操作日志

## 请不要

- 不要对生产站点进行未授权的压力测试或漏洞利用。
- 不要在报告中包含真实用户的隐私数据，请打码。
