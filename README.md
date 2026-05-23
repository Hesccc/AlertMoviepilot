# Splunk Alert to MoviePilot Message Add-on (TA-alert_moviepilot)

`TA-alert_moviepilot` 是一个专为 Splunk 设计的技术附加组件（Technical Add-on），它提供了一个自定义警报动作（Alert Action），用于将 Splunk 警报触发时的搜索结果直接转发给 MoviePilot 的消息通知接口。

该组件会将首行告警结果格式化为易读的文本信息，自动重构 Splunk 的搜索结果链接，并通过 HTTP/HTTPS 请求以 JSON 格式发送。

---

## 🌟 核心特性

- **零第三方依赖（Zero-Dependency）**：完全基于 Splunk 附带的原生 Python 3 环境及内置标准库开发，无需安装任何额外的 Python 第三方包，确保系统升级或迁移时的良好兼容性。
- **自定义域名替换（Link Reconstruction）**：支持在发送告警前，将 Splunk 默认生成的内网或临时搜索结果链接（`results_link`）自动替换为可通过外网或特定网络访问的互联网域名/IP，方便用户在移动端通过点击链接直接回溯 SIEM 告警详情。
- **智能字段截断（Smart Truncation）**：如果结果中某个字段的值在 UTF-8 编码下长度大于或等于 20 字节，脚本会自动将其前 200 个字符截断并加上 `"省略..."` 后缀，防止超长文本导致消息通道溢出或格式崩坏。
- **灵活的安全性配置**：支持配置是否验证 HTTPS 证书。针对测试环境或使用自签名证书（Self-Signed Certificate）的接收端，可以直接关闭 SSL 验证。
- **自定义请求参数**：支持选择 HTTP 请求方法（GET/POST）以及设置网络超时时间（默认为 30 秒）。

---

## 📁 项目结构

```text
TA-alert_moviepilot/
├── appserver/
│   └── static/
│       └── appIcon.png                     # 应用图标
├── bin/
│   └── moviepilot_alert.py                 # 警报发送核心 Python 脚本
├── default/
│   ├── data/
│   │   └── ui/
│   │       └── alerts/
│   │           └── moviepilotalert.html    # 警报动作在 Web UI 中的配置表单
│   ├── alert_actions.conf                  # 警报动作定义与默认行为配置
│   └── app.conf                            # 应用元数据及安装状态配置
└── metadata/
    ├── default.meta                        # 应用读取/写入与导出权限模型
    └── local.meta                          # 本地权限覆盖配置
```

---

## 🔧 安装与部署

1. **部署位置**：本 Technical Add-on 需部署在触发警报的 Splunk 实例上，通常是 **Search Head**（搜索头）。
2. **手动安装**：
   - 将 `TA-alert_moviepilot` 文件夹拷贝到 Splunk 的应用目录下：
     - Windows: `%SPLUNK_HOME%\etc\apps\`
     - Linux/Unix: `$SPLUNK_HOME/etc/apps/`
   - 重启 Splunk 实例，或者访问 `http://<splunk-host>:<port>/debug/refresh` 刷新配置。

---

## ⚙️ 配置说明

安装成功后，当您在 Splunk 中保存搜索为警报（Alert）时，即可在触发动作中配置本组件。

### 警报动作配置参数详解

| 参数键值 (`param.*`) | Web UI 对应名称 | 必填 | 默认值 | 描述 |
| :--- | :--- | :---: | :--- | :--- |
| `url` | Url | **是** | - | 接收告警数据的完整 HTTP/HTTPS API 接口地址。 |
| `domain` | Internet Domain Name | **是** | `example.com` | 访问 SIEM 的互联网域名或 IP 地址，用于重构告警链接中的主机名部分。 |
| `method` | Method | **是** | `post` | 发送告警时使用的 HTTP 方法，可选 `POST` 或 `GET`。 |
| `verify_ssl_certificate` | Verify SSL Certificate | **是** | `1` (True) | 是否验证 HTTPS 证书。自签名证书环境建议设为 `False` (0)。 |
| `timeout` | Timeout | 否 | `30` | HTTP 请求超时时间（秒）。如果留空则默认为 30 秒。 |

---

## 🚀 消息体格式

MoviePilot 警报动作发送的数据为标准 JSON 格式，其结构如下：

### 请求 Headers

```http
Content-Type: application/json
```

### 请求 Body 示例

```json
{
  "title": "📌SIEM平台告警: 登录异常告警",
  "text": "🕞时间：[2026/05/24 00:33:33]\n⚔️告警规则：登录异常告警\n⬇首行告警结果⬇\n    user: admin\n    source_ip: 192.168.1.100\n    action: failure\n    reason: Password incorrect省略...\n⬆首行告警结果⬆\n🔗搜索结果Link：https://your-splunk-domain.com/app/search/alert?sid=scheduler__admin__search__RND_at_1716508800_123"
}
```

> [!NOTE]
> - `results_link` 会通过匹配原链接中的 `/app` 路径，并使用配置的 `Internet Domain Name` 进行重新拼装，从而保证在外部网络下也能通过该链接直接跳转至 Splunk 的警报结果页面。
> - `⬇首行告警结果⬇` 中展示的是警报触发时搜索结果的**第一行数据**。

---

## 🔍 日志与故障排查

若出现告警未发送成功或格式异常，可通过 Splunk 内部日志进行排查。

### 1. 查询运行日志

在 Splunk 搜索栏中执行以下命令，检索该 Alert Action 的执行日志：

```splunk
index=_internal sourcetype=splunkd moviepilot_alert.py
```

或者使用包含关键字的查询：

```splunk
index=_internal sourcetype=splunkd "moviepilot"
```

### 2. 常见问题解决

- **日志提示：`请求失败: HTTPSConnectionPool(host='...', port=443): Max retries exceeded`**
  - **原因**：接收端使用的是自签名证书，或者证书链不完整，导致 SSL 验证失败。
  - **解决方法**：在警报的配置界面中，将 **Verify SSL Certificate** 选项设置为 **False**，然后保存重新测试。
- **链接无法打开**
  - **原因**：配置的 `Internet Domain Name` 不正确，或者外网无法直接访问该域名/IP。
  - **解决方法**：检查警报动作中的 `Internet Domain Name` 是否填写正确（不需要带 `http://` 或 `https://`，脚本会自动补全 `https://` 前缀）。
- **字段被过度截断**
  - **原因**：脚本中设计了当字段值字节长度超过 20 字节时截断为 200 字符的机制。
  - **解决方法**：如需显示更完整的字段数据，可根据需求修改 `bin/moviepilot_alert.py` 中的限制逻辑。
