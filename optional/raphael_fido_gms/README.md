# raphael_fido_gms（选装）

这是 Redmi K20 Pro HyperOS 4 移植包上的选装 Magisk 模块，用来绕过小米扫一扫处理 `FIDO:/` 二维码时卡住的问题。

它不是刷机必需项，也没有写进修正刷机包。只有需要用手机扫描电脑上的 FIDO / 通行密钥二维码时再装。

## 适用情况

这台 K20 Pro 的 vendor 仍是原厂 MIUI 12.5，FIDO 安全芯片程序是 2021 年的 `mfido`。HyperOS 4 带来的小米 FIDO 组件会对不上，扫到 `FIDO:/` 后会跳到小米密码管理并马上失败。

本模块会：

1. 覆盖挂载一份改过的小米扫一扫，把 `FIDO:/` 二维码交给 Google Play 服务
2. 停用小米自己的 `com.fido.asm`
3. 把系统默认通行密钥提供方改成 Google 密码管理器

普通扫码、翻译不受影响。手机需要已安装可用的 Google Play 服务，并登录 Google 账号。

## 安装

1. 下载 [`raphael_fido_gms.zip`](https://github.com/elmagnificogi/RedmiK20ProHyperOS4/releases/download/v1.1.0/raphael_fido_gms.zip)
2. 在 Magisk 中安装该模块
3. 重启
4. 用系统扫一扫扫描电脑上的 `FIDO:/` 二维码，确认进入 Google Play 服务的跨设备通行密钥界面

SHA-256：

`2428C6F073E9E70A1A9C4FB9A8A7626B3D01B11243AF88A234F0F91F9EF59795`

## 撤销

在 Magisk 里禁用或卸载该模块并重启。如需重新启用小米 FIDO 组件：

```sh
pm enable com.fido.asm
```

## 说明

- 个人 Daybreak 仍然要求实体 FIDO2 安全密钥。本模块只解决这台移植机扫码后卡住的问题，不能把手机通行密钥变成硬件安全密钥。
- Windows 11 跨设备通行密钥完成后，安卓手机有时仍会提示失败。如果电脑端已经成功，以电脑结果为准。
