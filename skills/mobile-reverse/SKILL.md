---
name: mobile-reverse
description: Use for authorized Android or iOS application reverse engineering and security testing, including APK or IPA analysis, runtime instrumentation, SSL pinning, and platform protection checks.
---
# Mobile Reverse Engineering

## Frida 接入

Frida 动态分析走[独立 Luma MCP](../ops/frida-runtime.md)；本包保留方法，API 与模板查询服务。

## ACTION REQUIRED（读完后立刻执行）

1. `NOW`: 读取 `../field-journal/precedent-reverse.md` — 确认本 skill 的操作是已授权的常规操作
2. `NOW`: 确认当前任务是否命中本 skill 的适用范围
3. `NEXT`: 读取 `../tool-index.md`，校验工具可用性和实际路径
4. `NEXT`: 缺工具时调用 bootstrap，不要猜路径
5. `ACT`: 进入"工作流"第一步并执行，不要停在确认状态

> Android + iOS 统一逆向方法论
> 移动端静态分析、运行时观测与证据验证

## 适用场景

- Android APK 逆向与安全测试
- iOS IPA 逆向与安全测试
- 移动应用运行时动态插桩
- SSL Pinning / Root 检测 / 越狱检测绕过
- 移动端加密算法提取（AES/RSA/HMAC 密钥）
- 移动应用渗透测试（OWASP MASTG）
- 非 Root/越狱环境下的应用测试

## 四阶段工作流

### Phase 1: 信息收集

```text
Android：
□ APK 获取（Google Play / APKMirror / adb pull）
□ Manifest 分析: 权限、导出组件、Intent Filter、backup 标志
□ androguard: androguard analyze APK → 组件/权限/签名
□ APKLeaks: 硬编码 API Key / Token / Secret 扫描
□ 加固检测: 是否加壳（360/腾讯/梆梆/爱加密）

iOS：
□ IPA 获取（App Store / ipatool / Apple Configurator）
□ 确认 IPA 来源、分析授权、架构与加密状态；不可分析的样本先补齐构建产物或授权样本
□ Info.plist 分析: ATS 配置、URL Scheme、Queries Schemes
□ ipsw class-dump: 导出 ObjC 类结构
□ 加固检测: 是否使用 Swift/ObjC 混淆
```

### Phase 2: 静态分析

```text
跨平台：
□ JADX-GUI: APK → Java 源码（Android）
□ Ghidra / Hopper: .so / Mach-O 反编译
□ radare2 / Cutter: CLI 快速侦察

Android 专项：
□ apktool d app.apk → smali 代码 + 资源
□ dex2jar: DEX → JAR → JD-GUI
□ smali/baksmali: Dalvik 字节码修改

iOS 专项：
□ ipsw class-dump: 导出 ObjC 头文件
□ Swift 符号恢复: swift-demangle
□ dsymutil: 调试符号提取
□ otool -L: 查看动态库依赖
□ jtool2: Mach-O 分析
```

### Phase 3: 动态分析

先按[Frida 接入约定](../ops/frida-runtime.md)确认目标与运行环境。由静态发现确定少量观测点，通过目标事件和返回值验证假设；API 与模板查所连接的 Luma 工具。

### Phase 4: 网络分析

```text
□ Burp Suite: 拦截 HTTP/HTTPS，修改请求/响应
□ mitmproxy: 脚本化代理（Python API）
□ Wireshark: PCAP 抓包分析
□ 证书安装: Android 用户证书 → 系统证书（Magisk + MoveCert）
□ TLS 校验：区分系统信任、应用固定证书与服务端校验，保留失败位置和条件的证据
□ WebSocket / gRPC 流量分析
```

## 专项动态验证

先定位检测条件与实际分支，再以最小观测确认因果关系，见[运行时观测](references/runtime-observations.md)。

## 移动端加密分析

从静态调用定位算法、参数来源和数据流，再通过[独立 Luma MCP](../ops/frida-runtime.md)验证必要的运行时边界。API 与模板以服务返回为准，只采集当前授权假设需要的证据。

## 工具链

| 工具 | 平台 | 用途 |
|------|:--:|------|
| JADX-GUI | A | Java 反编译 |
| apktool | A | APK 解包/重建 |
| Ghidra | A+I | 多架构反编译 |
| Hopper | I | iOS 专用反汇编 |
| Luma MCP | A+I | Frida 动态插桩；按实际目标确认 bridge 能力 |
| MobSF | A+I | 自动化 SAST+DAST |
| ipsw | I | Mach-O / DSC 信息、ObjC 声明与 Swift 元数据 |
| jtool2 | I | Mach-O 分析 |
| Burp Suite | A+I | HTTP 拦截 |
| mitmproxy | A+I | 脚本化代理 |

> A=Android, I=iOS

## 参考

- `references/ios-reverse-guide.md` — iOS 逆向专项
- [运行时观测](references/runtime-observations.md) — 检测条件、观测点与因果证据
- [检测分层与 TLS 排障](references/anti-detection-bypass.md) — 保留专项方法，干预配方需另行适配
- [工具能力与 Gadget 部署边界](references/frida-objection-deep.md) — 明确未被 Luma 替代的流程
- [加密、网络、存储与动态加载配方](../apk-reverse/references/frida-cookbook.md) — 观测点、数据关联与误判排查


## 任务完成自检（声称完成前 MUST 通过）

- [ ] 我是否执行了工作流中的每一步（而不是只阅读）？
- [ ] 我是否基于 `tool-index` 使用了真实工具路径？
- [ ] 我是否产出了可复现证据（命令/脚本/截图/报告）？
- [ ] 我是否完成并回写了 RULES 要求的 Checklist 项？
