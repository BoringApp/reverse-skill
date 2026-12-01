# Android 高级逆向参考

Frida 动态验证通过[独立 Luma MCP](../../ops/frida-runtime.md)执行；具体 API 与探针模板从连接的服务查询。

> 覆盖 Native SO 分析、网络与环境检测、加固识别、Flutter/React Native 分析。

Java 重载、构造函数、ClassLoader、native 地址、内存取样和数据关联的方法见[专项配方](frida-cookbook.md)。**这些方法需要按目标实现，不能视为 Luma 已内置的专项脚本。**

---

## Native SO 逆向

### 分析流程

```text
1. 从 APK 中提取 .so 文件
   unzip app.apk lib/arm64-v8a/*.so -d extracted/

2. 确认架构和基本信息
   file libxxx.so
   rabin2 -I libxxx.so

3. 找 JNI 入口
   - 搜索 JNI_OnLoad（动态注册）
   - 搜索 Java_com_xxx_yyy（静态注册）
   - nm -D libxxx.so | grep -i java

4. IDA/Ghidra 加载分析
   - 导入 JNI 头文件（jni.h 类型）
   - 标注 JNIEnv* 参数
   - 找 RegisterNatives 调用（动态注册的函数表）

5. 定位关键逻辑
   - 从 Java 层 native 方法名追踪
   - 从字符串（密钥、URL、错误信息）交叉引用
   - 从 crypto 库函数（AES/MD5/SHA）调用追踪
```

### JNI 函数注册

```c
// 静态注册：函数名 = Java_包名_类名_方法名
JNIEXPORT jstring JNICALL Java_com_example_app_Security_getSign(
    JNIEnv *env, jobject thiz, jstring input) { ... }

// 动态注册：在 JNI_OnLoad 中调用 RegisterNatives
static JNINativeMethod methods[] = {
    {"getSign", "(Ljava/lang/String;)Ljava/lang/String;", (void*)native_getSign},
};

JNIEXPORT jint JNI_OnLoad(JavaVM *vm, void *reserved) {
    JNIEnv *env;
    vm->GetEnv((void**)&env, JNI_VERSION_1_6);
    jclass clazz = env->FindClass("com/example/app/Security");
    env->RegisterNatives(clazz, methods, sizeof(methods)/sizeof(methods[0]));
    return JNI_VERSION_1_6;
}
```

### IDA 中分析 JNI 的技巧

```text
1. 导入 JNI 类型库
   File → Load File → Parse C Header → jni.h

2. 标注第一个参数为 JNIEnv*
   右键参数 → Set type → JNIEnv*
   这样 env->FindClass / env->GetMethodID 等调用会自动识别

3. 找 RegisterNatives
   搜索对 JNIEnv vtable offset 0x35C (ARM64) 的调用
   → 第三个参数是 JNINativeMethod 数组
   → 从数组中提取所有 native 函数地址
```

---

## SSL Pinning 绕过

先区分系统信任、主机名校验、应用证书固定与服务端错误，见[检测分层](../../mobile-reverse/references/anti-detection-bypass.md)。下表是候选定位点，不是通用已验证配方；Flutter/native 的位置需从目标版本解析，不能沿用固定字节特征。


### 各框架绕过

| 框架 | 绕过方法 |
|------|---------|
| OkHttp3 | Hook `CertificatePinner.check` 返回空 |
| Retrofit | 同 OkHttp（底层用 OkHttp） |
| Volley | Hook `HurlStack` 的 SSL 工厂 |
| Flutter | Hook `dart:io` 的 `SecurityContext`（需要特殊脚本） |
| React Native | Hook `OkHttpClientProvider` |
| WebView | Hook `WebViewClient.onReceivedSslError` |


---

## Root 检测绕过

### 常见检测方式

| 检测方式 | 绕过方法 |
|---------|---------|
| 检查 `/system/app/Superuser.apk` | Hook `File.exists()` 返回 false |
| 检查 `su` 命令 | Hook `Runtime.exec()` 拦截 su 调用 |
| 检查 `/proc/self/mounts` | Hook 文件读取，过滤 magisk 相关 |
| SafetyNet/Play Integrity | Magisk Hide / Zygisk + Shamiko |
| 检查 Magisk 包名 | 随机化 Magisk 包名 |
| 检查 `/data/adb/` | Hook `opendir`/`access` |


---

## 加固/壳识别与脱壳

先区分壳入口、真正业务 DEX、动态加载模块和 native 代码；记录加载器、解密/加载时点及同一次构建的产物。FART、BlackDex、内存定向取样是不同路线，应分别核对系统版本和权限。**本次未确认 Luma 有完整 DEX 提取器**，下表保留识别线索，不表示所列路线已适配或一定成功；提取后还须校验头部、长度、代码完整性与去重，见[动态加载配方](frida-cookbook.md#dex-与动态加载)。

### 常见加固厂商

| 加固 | 识别特征 | 脱壳方式 |
|------|---------|---------|
| 360 加固 | `libjiagu.so`、`com.stub.StubApp` | FART / Frida dump dex |
| 腾讯乐固 | `libshell*.so`、`com.tencent.StubShell` | FART / BlackDex |
| 梆梆加固 | `libDexHelper.so`、`com.secneo.apkwrapper` | FART |
| 爱加密 | `libexec.so`、`s.h.e.l.l` | Frida dump |
| 网易易盾 | `libnesec.so` | Frida dump |
| 娜迦 | `libnaga.so` | Frida dump |


---

## React Native / Flutter 逆向

### React Native

```text
1. 解压 APK → assets/index.android.bundle（JS 代码）
2. 格式化 JS → 搜索 API 地址、密钥、签名逻辑
3. 如果有 Hermes 字节码（.hbc 文件）→ 用 hermes-dec 反编译
4. Hook: 用 Frida hook Java 层的 ReactBridge
```

### Flutter

```text
1. Flutter 代码编译为 libapp.so（Dart AOT）
2. 无法直接反编译为 Dart 源码
3. 分析方法：
   - reFlutter 工具：patch libflutter.so 获取 snapshot
   - Doldrums：解析 Dart snapshot 恢复类/函数信息
   - Frida hook libflutter.so 中的关键函数
4. 网络分析：Flutter 不走系统代理，需要特殊处理 SSL
```

---

## 工具速查

| 工具 | 用途 | 安装 |
|------|------|------|
| jadx | Java 反编译 | 已在 bootstrap 中 |
| apktool | 解包/重打包 | 已在 bootstrap 中 |
| Luma MCP | 动态验证 | [接入约定](../../ops/frida-runtime.md) |
| MobSF | 自动化移动安全分析 | Docker 部署 |
| BlackDex | 免 root 脱壳 | APK 安装 |
| FART | ART 脱壳 | 刷入 ROM 或 Frida 版 |
| hermes-dec | Hermes 字节码反编译 | npm 安装 |
| reFlutter | Flutter 逆向辅助 | pip 安装 |
| Magisk + Shamiko | Root 隐藏 | 刷入 |

---

## 参考资源

| 资源 | 说明 | 链接 |
|------|------|------|
| OWASP MASTG | 移动安全测试指南 | https://mas.owasp.org/ |
| Android Security Awesome | Android 安全资源 | https://github.com/ashishb/android-security-awesome |
