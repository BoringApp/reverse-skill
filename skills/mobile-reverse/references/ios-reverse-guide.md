# iOS 分析要点

## 样本与环境

确认当前 case 授权的应用、设备和动作，记录 IPA/可执行文件来源、哈希、版本和架构。先检查加密状态；样本不可用于静态分析时，明确需要的构建产物或授权样本，不把本机已有工具或账号视为授权。

设备操作、文件获取与日志可由设备工具完成；动态探针通过[独立 Luma MCP](../../ops/frida-runtime.md)执行。记录设备标识、应用标识与实际 PID 的对应关系。

**未完整替代：IPA 获取、加密段处理、重签名与 Gadget 部署。** 设备内存可读不等于已经获得完整 IPA；在线提取与离线处理的输入、权限和产物校验不同。保留原包和处理后样本的哈希，逐个检查主程序、扩展与架构 slice 的状态。工具、账号凭据或开发环境需要独立准备；不沿用其他机器“已安装/已验证”的结论。见[部署边界](frida-objection-deep.md)。

### 样本获取与处理路线

| 路线 | 需要确认的输入和条件 | 产物与排障 |
| --- | --- | --- |
| 自有构建、客户提供 IPA/符号 | 应用版本、架构、构建配置及符号对应关系 | 优先保留可分析构建；不能拿另一版本的 dSYM 或偏移套用 |
| 从已授权账户/设备获取安装产物 | 安装包来源、设备权限、Bundle ID；下载/购买/凭据访问各有自己的操作授权 | 导出完整 bundle 后检查主程序、扩展、Frameworks 与资源，不只保存一个 Mach-O |
| 设备在线提取 | 目标能否在设备上加载、实际加密范围、采样时点与提取工具支持 | 对照安装包修复/重建产物并验证结构；不能把某一内存映射当成完整 IPA |
| 离线处理（原记录的 fairplay-decrypt 路线） | 工具支持的容器/架构、输入包及合法取得且匹配的凭据 | 与设备在线提取分开评估；缺少输入或格式不受支持时，不是 Luma Hook 失败 |

原 fairplay-decrypt 笔记中的可复用排障信息：主转换程序与配套数据文件需配套；输出目录是否允许覆盖要先确认；跳过未加密 slice 与成功处理加密 slice 是不同结果。用于取凭据的设备辅助程序和离线转换程序也是不同构建目标，前者可能需要完整 iOS SDK、签名工具和已配对设备，不能把仅有 Command Line Tools 的环境当作等价开发环境。

这些是原工具笔记的检查项，不是当前版本兼容性承诺；具体格式、凭据长度、构建命令与路径以采用版本的文档和诊断为准。本包不保留原笔记里其他机器的安装路径或“已验证可用”声明，也不把凭据写进案例正文。

## Mach-O 静态定位

容器内优先使用 `ipsw`，按 tool-index 确认可用版本；先看架构、加载信息、依赖库和符号，再进入函数分析。无需另装独立的 `class-dump` 程序：

```sh
ipsw macho info TargetBinary --header --loads
ipsw macho info TargetBinary --symbols --demangle
ipsw macho info TargetBinary --objc --objc-refs
ipsw macho info TargetBinary --swift
ipsw class-dump TargetBinary --headers --output ./headers
```

地址必须带明模块和坐标系；文件偏移、静态虚拟地址与带 ASLR slide 的运行地址不能直接混用。为后续观测保存定位依据。

### 静态专项检查

- 从 `LC_ENCRYPTION_INFO` / `LC_ENCRYPTION_INFO_64` 的 `cryptid` 判断对应 slice 的加密标记，不能由一个 slice 推断整个包。零标记也不证明文件完整或已经通过功能验证。
- Fat Binary 先确认目标架构；需要瘦身时输出新文件，保留原文件和架构对应关系。
- 区分导出符号与全部可见符号；符号被裁剪时仍可结合字符串、交叉引用和加载信息定位。
- ObjC 声明使用 `ipsw class-dump` 导出；符号与 Swift 元数据先用 `ipsw macho info --symbols --demangle` 和 `--swift` 检查。它们是静态分析工具，不是 Luma 自动完成的样本准备流程。

需要按架构或类缩小范围时，可继续使用 ipsw；输出文件写到当前 case：

```sh
# 按实际 slice 选择架构，不必先提取单独文件
ipsw macho info TargetBinary --arch arm64 --loads --symbols
# 定向查看 ObjC 类和地址，避免先导出全部类
ipsw class-dump TargetBinary --class 'TargetClass' --re
# 从 dyld shared cache 直接查看指定 framework
ipsw class-dump ./dyld_shared_cache_arm64e /System/Library/Frameworks/Foundation.framework/Foundation --headers --output ./headers
```

`ipsw class-dump` 输出的是 ObjC 元数据对应的声明，不是完整源码或 Swift 反编译结果。macOS 上的 `lipo`、`nm`、`otool` 等可作为可选交叉验证工具，不是此容器流程的前置依赖。

若类声明为空，先检查架构、加密状态、ObjC 元数据及工具支持，不能直接判为“没有业务逻辑”；纯 Swift、符号裁剪或优化后的实现还需从调用关系继续定位。

## Objective-C 与 Swift

- ObjC：从类、selector 和调用者定位实现；静态消息发送点不一定对应最终实现，需考虑继承、动态解析和消息转发。
- Swift：结合符号还原、类型信息和调用关系识别边界；缺少可读符号时从引用和数据流收窄范围。
- 验证某个方法行为时，先确认实际实现地址和加载时机。不要从类名或反编译伪代码推断调用已经发生。
- ObjC/Swift bridge 的可用性、方法表达方式和探针代码以当前 MCP 的查询与模板为准。

### 消息派发与 ABI

ObjC 方法查找涉及缓存、类方法列表、父类、动态方法解析和消息转发；从静态 selector 找到候选后，仍需核对当前接收对象与实际实现。区分类方法和实例方法，考虑 swizzling 后实现变化。

在通常的 ObjC 方法 ABI 中，隐藏参数包含接收者和 selector，后面才是显式参数；结构体返回、浮点值、可变参数和桥接包装不能按普通指针数组猜解。探针的参数表达以当前模板为准，selector 也不能直接当 C 字符串读取。

Swift 名称修饰可编码模块、类型、方法与参数/返回类型；符号还原有助于定位，但优化、泛型特化、协议 witness 和桥接 thunk 可能产生多个实现。优先关联调用者与真实数据流，不从符号文本推断内存布局。

### CommonCrypto 等加密边界

从调用者确认操作方向、算法、选项、输入长度、IV 与输出长度，并区分一次性调用和分块上下文。进入/返回事件要成对关联，输出仅在调用结束且状态有效时解释。**未确认 Luma 内置完整 CommonCrypto 提取配方**；通用 native handler 只是实现基础。更多关联要点见[加密与签名](../../apk-reverse/references/frida-cookbook.md#加密与签名)。

## iOS 网络与本地数据专项

以下均是按目标选择的候选观测点，**未确认 Luma 内置这些专项配方**，不是直接复制名称即可生效的 Hook 清单。

| 专项 | 定位线索 | 观测与误判排查 |
| --- | --- | --- |
| NSURLSession | 请求构造、task、delegate/回调、认证 challenge | 关联同一个 task 的请求、重定向、响应和错误；异步回调与创建请求可能不在同一线程 |
| Alamofire | 实际版本中的请求适配与 ServerTrustManager 等信任处理 | Swift 泛型、优化和桥接影响定位；不能假定只处理系统信任就覆盖库内策略 |
| AFNetworking | AFSecurityPolicy 及调用者 | 区分信任、域名与证书固定条件，记录失败结果的消费分支 |
| SecTrust / native TLS | 系统信任评估、应用固定值、第三方 TLS 库 | 按版本确认接口与返回语义；libcurl/native 流程不一定经过同一个 ObjC 方法 |
| Keychain | SecItem 查询/更新、属性条件与调用状态 | 区分不存在、权限/访问组不符、设备状态不满足和查询失败；不能由空结果推断“没存数据” |
| 文件 / Preferences / SQLite | 路径、域/key、绑定参数、事务与 WAL | 关联业务动作；磁盘快照与内存状态可能不同，设备取文件不等于完成一致性采集 |

网络抓包、代理和证书安装由设备/网络工具配合；进程内看到明文不等于已获得完整网络记录。只采集授权问题所需字段，保留事件与静态调用点的对应关系。

## 行为与证据

围绕明确的业务操作，关联静态位置、界面触发、调用事件、返回值和日志。环境检测、TLS 校验、存储变更等问题参照[运行时观测](runtime-observations.md)。

需要观察启动阶段时，由 Luma 管理 spawn/resume，并确认探针生效顺序；设备工具不同时改变同一应用的生命周期。结论记录观察条件与未覆盖的路径，清理由原服务完成。
