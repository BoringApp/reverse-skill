# Frida 执行入口：独立 Luma MCP

reverse-skill 保留分析方法与证据要求，frida-luma-mcp 管理运行时、探针和事件。沿用当前 case 的 scope 授权；不再安装 Frida CLI 或维护另一套运行器。

## 接入与协作

- 在选定客户端注册 frida-luma-mcp，配置和通用工作流见其 README / 薄 Skill；具体 API 与模板查询已连接的服务。
- `LUMA_FRIDA_REMOTE` 使用 Core 可达的 `host:port` 或 `[IPv6]:port`。宿主转发 42598 时，Docker 中可配置 `host.docker.internal:42598`；容器内的 `127.0.0.1` 指自身。
- 文件路径属于 Core 所在环境；每个独立 Core 使用独立数据卷，样本与产物通过明确挂载或传输衔接。
- ios-suite 负责 UI/OCR、文件和日志；Luma 管理应用启动时，两边不并行改变同一应用的生命周期。

## 能力边界与按需参考

基于固定 Luma 4.1.0 源码核对。通用工具存在不等于专项配方已实现或目标已验证。

| 内容 | 状态与参考 |
| --- | --- |
| 枚举、attach、spawn/resume、Hook、事件、符号、内存和线程 trace | 有对应通用工具；启动时序和目标支持需实测。见[动态分析方法](../reverse-engineering/tools-dynamic.md#frida-dynamic-instrumentation) |
| API 与模板 | `lookup_frida_api` 查 GumJS 声明；handler/instrument 模板不包含完整业务配方。Java 需确认 frida-java-bridge 等依赖 |
| iOS 静态分析、ObjC/Swift、CommonCrypto、网络和存储 | [iOS 指南](../mobile-reverse/references/ios-reverse-guide.md)；ipsw 做静态检查，运行时专项配方需按目标编写 |
| 环境检测、TLS 与反调试 | [分层分析](../mobile-reverse/references/anti-detection-bypass.md)；未确认内置通用绕过套件 |
| IPA/DEX 提取、Gadget、Objection 专项流程 | [部署与能力边界](../mobile-reverse/references/frida-objection-deep.md)；未完整替代，需独立工具或专项实现 |
| Android 与专用运行时 | 按需读[加密/网络/存储配方](../apk-reverse/references/frida-cookbook.md)和[IL2CPP 经验](../field-journal/seed-014_unity-il2cpp-reverse.md)；未确认等价内置配方 |

## 证据与资源归属

用静态假设确定少量观测点，记录设备/PID、session/hook/event ID 与完整事件。无匹配事件不证明行为不存在；模板返回或编译成功不算目标验证通过。

检查已有会话归属，只清理本任务创建的资源。超时先查状态，不重复注入；启动期结论须记录探针实际生效时点。
