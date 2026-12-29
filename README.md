# iDeck Mac — 把旧 iPhone / iPad 变成 Mac 的「AI 审批台 + 原生多点触控板」

> 零外部依赖 · 纯本地局域网 · 免越狱免装 App · 兼容 iOS 15+（iPhone 7 到 iPhone 17 / iPad 均可）

抽屉里吃灰的旧 iPhone 或旧 iPad，不需要越狱、不需要从 App Store 装任何客户端，只要打开 Safari（或无缝内嵌进 [PhoneBox](https://github.com/ersinkoc/phonebox)），就能立刻变身为 Mac 的**实体感桌面副屏控制台**。

---

## 这对谁有价值？

### 1. 对重度 AI 编程用户（Antigravity / Codex 开发者）
当你在 Mac 上同时跑多个 AI Coding Agent 时，最消耗注意力的往往不是写代码，而是**频繁切窗口看进度、点授权**：
* **独立副屏批阅权限**：把旧手机立在键盘旁，Agent 发起高风险命令时直接高亮弹出命令原文与工作目录，伸手点一下 **「允许 / 始终放行 / 拒绝 / 转电脑」**，主屏幕写代码或看文档完全不被打断。
* **智能免打扰**：自动放行沙盒内的常规安全操作，只拦截真正突破沙盒（`BypassSandbox`）或需要人工把关的命令；同类常用命令点一次 **「始终放行」** 即可写入本地白名单。
* **离线自动回退，绝不卡死**：一旦手机息屏或关掉页面超过 8 秒，新请求毫秒级回退给电脑弹窗，工作流零阻塞。

### 2. 对普通 Mac 用户与桌面极客
即使你不用 AI 编程工具，它依然能把旧手机/旧平板变成一块**高颜值的无线 Mac 触控板**：
* **接近原生 Mac 触控板的手势体验**：支持单指移动/轻点左键/双击、双指像素级自然滚动/轻点右键，以及 **三指上滑（调度中心）、三指下滑（应用窗口）、三指左右滑（切换桌面）、四指张开（显示桌面）、四指捏合（聚焦搜索）**。
* **专为小屏优化的单手拖选**：底部内置 `左键` | `按住拖选（锁定开关）` | `右键`，哪怕在 4.7 寸的 iPhone 7 上也能单手轻松框选文件、拖选文字、拖移窗口。
* **多机型与横竖屏自适应**：采用流体排版与安全区适配，从老款 iPhone 7 到新款 iPhone 17、iPad 横竖屏都能自然缩放；检测到 iPad 时自动弹出一次四指手势冲突引导。
* **极致轻量与隐私安全**：后端仅依赖 macOS 自带的 Python 3 标准库与原生 `CoreGraphics` 框架，**零云端、零账号、零第三方依赖**，所有数据仅在本地局域网流转。

### 3. 对 PhoneBox 的 iOS 用户
[PhoneBox](https://github.com/ersinkoc/phonebox) 是一款极佳的开源桌面副屏工具，但其原版的 **AI 审批弹窗** 与 **触控板** 仅向安卓原生 App 开放，iOS 浏览器面板无法使用。本项目自动复用 PhoneBox 的局域网 HTTPS 证书，通过 PhoneBox 原生的 `Custom HTML` 组件**零侵入无缝内嵌**，让旧 iPhone / iPad 同样拥有完整体验。

---

## 快速安装（macOS）

```bash
chmod +x install.sh uninstall.sh
./install.sh
```

安装脚本会自动完成：
1. 若本机装有 PhoneBox，自动导出其 `lan-cert.pfx` 证书并开启同源 HTTPS（默认 `8769` 端口；本地 Hook HTTP 为 `8768` 端口）；
2. 注册 `launchd` 开机自启后台服务（`local.ai.approval.deck`）。

### 使用方式 A：独立在 Safari 全屏打开（无需 PhoneBox）
* **AI 审批台**：`http://<你的Mac局域网IP>:8768/`
* **Mac 触控板**：`http://<你的Mac局域网IP>:8768/trackpad`
* 在 Safari 点分享 → **「添加到主屏幕」** 即可全屏无地址栏运行。

### 使用方式 B：无缝嵌入 PhoneBox（推荐）
在 PhoneBox 设置页（`http://127.0.0.1:8765`）添加 `Custom HTML` 组件，填入：
* **AI 审批台**：`https://<你的Mac局域网IP>:8769/?embed=1`（建议开启 `swipe` 横向滑动切页）
* **Mac 触控板**：`https://<你的Mac局域网IP>:8769/trackpad`

> **首次配置注意两件事**：
> 1. 使用 HTTPS 嵌入前，先在 iPhone / iPad 的 Safari 直接访问一次 `https://<你的Mac局域网IP>:8769/` 确认信任本地证书；
> 2. 如需启用触控板控制 Mac 光标，请在 macOS `系统设置 → 隐私与安全性 → 辅助功能 / 设备控制` 中打开 **`Python.app`** 开关。

---

## 接入 AI 审批 Hook

### Antigravity（`~/.gemini/config/hooks.json`）
```json
{
  "ai-approval-deck": {
    "PreToolUse": [
      {
        "matcher": "run_command",
        "hooks": [
          {
            "type": "command",
            "command": "curl -s --noproxy 127.0.0.1 --max-time 95 -X POST http://127.0.0.1:8768/api/hooks/antigravity/permission -H \"Content-Type: application/json\" --data-binary \"@-\" || exit 0",
            "timeout": 100
          }
        ]
      }
    ]
  }
}
```

### Codex（`~/.codex/hooks.json`）
```json
{
  "hooks": {
    "PermissionRequest": [
      {
        "matcher": "*",
        "hooks": [
          {
            "type": "command",
            "command": "curl -s --noproxy 127.0.0.1 --max-time 95 -X POST http://127.0.0.1:8768/api/hooks/codex/permission -H \"Content-Type: application/json\" --data-binary \"@-\" || exit 0",
            "timeout": 100
          }
        ]
      }
    ]
  }
}
```

---

## 推荐的 PhoneBox 4 页卡横竖屏布局
1. **Home**：时钟 + 天气 + 全平台媒体播放 + CPU / 网络 + 内存 / VRAM（竖屏 `6×12` 纵向排列）
2. **AI**：左侧 Antigravity / Codex 双环配额 + 右上大审批台 + 右下活跃会话（竖屏上双环、中审批台、下会话）
3. **Shortcuts**：4×3 自定义原生 App 图标快捷按键台
4. **Trackpad**：横屏 `12×6`、竖屏 `6×12` 满屏多点触控板

## 卸载
```bash
./uninstall.sh
```
