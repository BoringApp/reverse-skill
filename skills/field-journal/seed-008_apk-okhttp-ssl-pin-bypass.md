# [种子] APK TLS 校验路径分析

## 场景分类
APK 逆向 / 移动安全测试

## 目标概述
定位 OkHttp 或自定义证书校验造成的请求失败，区分系统信任、主机名检查与应用证书固定。

## 分析流程

1. 确认授权样本、设备与目标进程，记录基线请求和错误。
2. 用 jadx 搜索 `CertificatePinner`、`checkServerTrusted` 与 `HostnameVerifier`，追踪调用者。
3. 通过[独立 Luma MCP](../ops/frida-runtime.md)查询当前运行时 API 和模板，设置少量观测点。
4. 触发同一请求，关联调用、返回值和错误；如需改变校验行为，先确认该实验在授权范围内。
5. 记录完整事件与静态位置，清理本任务探针和会话。

## 可复用经验

**替代状态：方法保留，未确认 Luma 内置此专项配方。** 多层 TrustManager/HostnameVerifier/CertificatePinner 的定位与验证见[检测分层](../mobile-reverse/references/anti-detection-bypass.md)，第三方套件采用见[配方评估](../apk-reverse/references/frida-bypass-kit.md)。

- 证书错误本身不能证明存在证书固定，还需区分系统信任、主机名及服务端错误。
- 同一应用可能使用多套网络栈，一处观测结果不能代表所有请求。
- 启动阶段行为需核对 spawn/resume 与探针实际生效时点。
- 混淆后可从 OkHttpClient.Builder 的实例化与调用关系反查校验实现。
- Flutter 等 native 网络栈需单独定位，不能套用 Java 类模板。

## 脱敏要求
本条目为基于公开技术模式的种子案例，不代表真实目标或已通过的环境验证。
