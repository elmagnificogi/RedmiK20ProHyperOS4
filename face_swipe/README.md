# Redmi K20 Pro 上滑后才启动人脸识别

适用机型为 raphael，系统为 HyperOS 4 移植包 OS4.0.0.16.XPCCNXM，SystemUI 版本 17.03.260226.r（202602260）。`face_magisk/raphael_faceunlock_swipe.zip` 是实机已装上的 v1.3 Magisk 包。

## v1.2 为什么还会弹前摄

清空 `config_face_auth_wake_up_triggers` 只管普通唤醒。遇到全屏来电一类会遮挡锁屏的界面，遮挡状态变化时 SystemUI 还会请求人脸识别。充电动画显示和消失也各有回调。请求可以先排队，等系统允许识别时再执行，因此看到摄像头弹出的时刻不一定是请求产生的时刻。

实机 v1.2 日志里有三种已执行的请求。拔插电源亮屏后，充电动画触发的请求等了约 2 秒才执行。另一次密码界面触发的请求间隔约 13 秒，在下一次亮屏时执行。锁屏遮挡变化也多次单独触发了识别。日志没有足够的信息把每一次遮挡归因到具体应用。

## v1.3 的判断

- 只在锁屏可见、屏幕已亮、用户尚未解锁、指纹未按下时开始跟踪本次单指触摸。只在内存中比较这次手势的方向、距离、设备和按下时间，不写入触摸日志。
- 系统锁屏要通过原有的上滑判定和误触检查。纯黑主题使用 MAML，实机上滑走的是 `AwesomeLockScreenView` 和 `AwesomeLockScreen.unlocked`。这一条要求同一个视图收到向上松手，随后 200 毫秒内发出不带应用 Intent 的解锁指令。要在主题将 CANCEL 改成 UP 之前取原始动作。
- 在 `DeviceEntryFaceAuthRepositoryImpl.requestAuthenticate` 入队前，只接收上滑后 800 毫秒内、同一用户的主密码界面请求。密码界面本身不能授权。手势还没结束时若密码界面已出现，系统面板在有效松手后再请求一次。
- 在认证协程设置运行状态前复查，一次上滑最多启动一次。用户切换、指纹按下或解锁、锁屏遮挡、离开密码界面、熄屏和重新唤醒都会使旧手势失效。关闭本次请求的检测回退，禁止硬件错误自动重试。上述时间窗口是本版采用的保守取值，仍需实机回归。
- 保留系统原有的密码、指纹、人脸认证结果及锁定策略。只调整 SystemUI 的锁屏人脸启动条件，不改拍照、视频通话或应用主动使用相机的功能。

## 在 Windows 上构建

需要 Python 3.11+、JDK 17、Android SDK Build Tools 33.0.2、API 33 的 android.jar 和 [Apktool 2.12.1](https://github.com/iBotPeaches/Apktool/releases/tag/v2.12.1)。构建脚本校验工具、目标类及所用字段和方法。如果机型或 SystemUI 有变化，先复核调用关系。

在仓库根目录操作。优先从设备当前实际挂载的 APK 构建，保留已经装上的其他界面修改。下面的输出目录必须尚未创建。

```powershell
$jdk = 'D:/JSDK'
$bt = 'D:/Android/Sdk/build-tools/33.0.2'
$jar = 'D:/Android/Sdk/platforms/android-33-ext5/android.jar'
$base = '_work/face-input'
$out = '_work/face-v13'
New-Item -ItemType Directory -Force -Path $base | Out-Null
& 'D:/Android/Sdk/platform-tools/adb.exe' pull /system_ext/priv-app/MiuiSystemUI/MiuiSystemUI.apk "$base/MiuiSystemUI.apk"
python -B face_swipe/build.py --jdk $jdk --build-tools $bt --android-jar $jar --apktool _work/apktool_2.12.1.jar --apk "$base/MiuiSystemUI.apk" --out $out
```

输出的 `MiuiSystemUI-unsigned.apk` 是中间产物，不能直接安装。保留原 APK 的资源、清单和系统锁屏机制。

### Magisk 实机打包（无平台私钥）

仓库里没有这台 ROM 的平台签名私钥。用 AOSP 测试证书（`platform.pk8` / `c8a2e9bc…`）给 SystemUI 签名后，开机时 PackageManager 会报 `Signature mismatch on system package com.android.systemui for shared user android.uid.system`，`system_server` 循环崩溃。

这台机器上能开机的做法是：把**构建输入 APK**里原来的 `APK Sig Block 42` 整段插回未签名包，证书仍是系统平台身份。`apksigner verify` 会因内容摘要对不上而失败，但 Magisk 挂载后可以进系统。实机 v1.3 就是这样打的。

```powershell
python -B face_swipe/package_magisk.py --orig "$base/MiuiSystemUI.apk" --unsigned "$out/MiuiSystemUI-unsigned.apk" --out $out --copy-to-tree
```

输出 `MiuiSystemUI-origsig.apk` 和 `raphael_faceunlock_swipe-v1.3.zip`。`--copy-to-tree` 会更新 `face_magisk/`。模块 ID、overlay 和 dalvik 缓存清理与 v1.2 相同。安装后必须重启。

请勿把 AOSP 测试证书签过的 SystemUI 装进 Magisk。请勿把签名私钥放进仓库。

### ROM 平台签名打包

签名方若持有与目标 ROM 相同的受信任平台签名身份，签完后用下面命令生成 Magisk 包。脚本会核对 APK 签名、平台证书、对齐及签名前后的内容。此机系统平台证书 SHA-256 为 `c9009d01ebf9f5d0302bc71b2fe9aa9a47a432bba17308a3111b75d7b2149025`，和 overlay 的 Android 证书不同。

```powershell
python -B face_swipe/build.py --jdk $jdk --build-tools $bt --out $out --signed "$out/MiuiSystemUI-signed.apk"
```

通过检查后输出 `raphael_faceunlock_swipe-v1.3.zip`。

## 验证

在单独目录解码原始 APK，执行主机测试。测试用例从 ROM 读取全部人脸事件，使用模拟的系统状态执行实际的 Java 判断逻辑，并检查补丁能否匹配原始代码。主机测试不代表已经在设备上运行过修改版。

```powershell
& "$jdk/bin/java.exe" -jar _work/apktool_2.12.1.jar d -r -o "$base/decoded" "$base/MiuiSystemUI.apk"
python -B face_swipe/test.py --jdk $jdk "$base/decoded"
```

安装受信任的模块后需重启并先用密码解锁一次，随后逐项核对。

1. 单独电源键、来电与挂断、通知、短信、插拔电源、抬手、下拉通知、点开通知跳密码界面，均不弹前摄。
2. 指纹成功、失败、按住后松开，均不触发人脸。指纹失败后重新主动上滑才允许扫脸。
3. 在系统锁屏及 MAML 主题分别测试短划、横划、取消、多指和应用快捷键，前摄均保持收回。正常上滑进入密码界面，只扫一次。
4. 上滑后立刻熄屏再唤醒，或切换用户，不能补跑上次请求。密码、指纹仍能正常解锁。
5. 只看 `DeviceEntryFaceAuthRepositoryLog` 里真正的 `Running authenticate` 和电机记录。上层 `Requesting face auth` 仍可能出现。若与纯黑下拉模块共用同一挂载路径，需确认实际挂载的 SystemUI 包含本版补丁。
