# PhoneBox iOS Companion (AI Approval Deck + Mac Trackpad)

面向 **旧 iPhone / iPad + macOS** 用户的轻量级 [PhoneBox](https://github.com/ersinkoc/phonebox) 伴侣服务。

PhoneBox 原版的 **AI 权限审批弹窗** 与 **多点触控板** 目前仅向安卓原生 App 开放，iOS 浏览器面板（Browser panel）无法使用。本项目使用**零外部依赖的纯 Python 3 标准库 + macOS 原生 `CoreGraphics`**，复用 PhoneBox 局域网 HTTPS 证书，通过 PhoneBox 的 `Custom HTML` 组件无缝内嵌，补齐这两块核心能力。

---

## 核心功能

### 1. AI 审批台（Antigravity + Codex）
* 接管 Antigravity（`~/.gemini/config/hooks.json`）与 Codex（`~/.codex/hooks.json`）的本地审批 Hook；
* **免打扰过滤**：Antigravity 沙盒内自动放行的命令静默通过，仅把 `BypassSandbox` 等需要人工把关的命令推到手机；
* **一键「始终放行」**：手机端点击即可将同类命令前缀写入本地 `allowlist.json`；
* **防卡死兜底**：手机锁屏或离线超过 8 秒自动毫秒级回退电脑弹窗，绝不阻塞开发流。

### 2. Mac 原生多点触控板（适配 iPhone / iPad）
* **单指**：移动光标（带加速度曲线）、轻点左键、双击；
* **双指**：自然滚动（像素级平滑）、轻点右键；
* **单手拖选**：底部提供 `左键` | `按住拖选（锁定开关）` | `右键`，小屏单手即可拖选文字/框选文件/拖移窗口；
* **三指手势**：上滑调度中心、下滑应用窗口、左右切换桌面空间；
* **四指手势**：张开显示桌面、捏合聚焦搜索（检测到 iPad 时自动弹出一次手势冲突关闭引导）；
* **全机型自适应**：基于 `clamp()` 与 `safe-area-inset-*`，兼容 iPhone 7、iPhone 17、iPad 横竖屏。

---

## 快速安装（macOS）

```bash
chmod +x install.sh uninstall.sh
./install.sh
```

脚本会自动：
1. 从 `~/Library/Application Support/PhoneBox/lan-cert.pfx` 导出本地证书，开启 HTTPS（默认端口 `8769`，本地 Hook HTTP 端口 `8768`）；
2. 注册 `launchd` 登录自启服务（`local.ai.approval.deck`）。

### 嵌入 PhoneBox
在 PhoneBox 设置页（`http://127.0.0.1:8765`）添加 `Custom HTML` 组件，填入：
* **AI 审批台**：`https://<你的Mac局域网IP>:8769/?embed=1`（建议开启 `swipe` 横向滑动切页）
* **Mac 触控板**：`https://<你的Mac局域网IP>:8769/trackpad`

> 首次在 iPhone / iPad 上使用时，请先用 Safari 直接打开一次 `https://<你的Mac局域网IP>:8769/` 确认信任本地证书；同时在 macOS `系统设置 → 隐私与安全性 → 辅助功能 / 设备控制` 中打开 **`Python.app`** 开关以启用触控板光标控制。

### 接入 AI 审批 Hook

**Antigravity**（`~/.gemini/config/hooks.json`）：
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

**Codex**（`~/.codex/hooks.json`）：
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
1. **Home**：时钟 + 天气 + 媒体 + CPU/网络 + 内存/VRAM（竖屏 `6×12` 纵向排列）
2. **AI**：左侧 Antigravity / Codex 双环配额 + 右上大审批台 + 右下活跃会话（竖屏上双环、中审批台、下会话）
3. **Shortcuts**：4×3 自定义原生 App 图标快捷按键台
4. **Trackpad**：横屏 `12×6`、竖屏 `6×12` 满屏多点触控板

## 卸载
```bash
./uninstall.sh
```
