# ideck-mac

> 把抽屉里吃灰的旧 **iPhone / iPad** 零成本变成 Mac 的 **「AI 代理审批台 + 原生多点触控板 + 桌面控制台」**。  
> 零外部依赖（纯 Python 3 标准库 + macOS `CoreGraphics`）· 纯本地局域网 · 免越狱免装 App · 兼容 iOS 15+（iPhone 7 到 iPhone 17 / iPad 横竖屏全适配）

---

## 与原项目 [PhoneBox](https://github.com/ersinkoc/phonebox) 的关系

本项目不是 PhoneBox 的 fork，而是 **PhoneBox 的零侵入独立伴侣扩展（也可脱离 PhoneBox 独立运行）**：

* **保留 PhoneBox 的全部原有优势**：时钟天气、全平台音乐播放（搭配 `nowplaying-cli` 支持网易云/浏览器等）、硬件监控、AI 额度统计、活跃会话与快捷按键台。
* **精准补齐 PhoneBox 对 iOS 设备的两块能力空缺**：PhoneBox 官方出于安全边界和原生架构原因，将 **AI 权限审批弹窗** 与 **多点触控板（`window.Android.trackpad`）** 限制在安卓实体 App 内，iPhone / iPad 的浏览器面板（Browser panel）无法使用。
* **无缝融合**：`ideck-mac` 自动复用 PhoneBox 本地的 `lan-cert.pfx` 证书提供同源 HTTPS，通过 PhoneBox 原生的 `Custom HTML` 组件直接内嵌到页卡中，让旧 iPhone / iPad 在同一个全屏界面里同时拥有 PhoneBox 生态 + AI 审批 + Mac 多点触控板。

---

## 这对谁有意义？

### 1. 对重度 AI 编程用户（Antigravity / Codex / Claude 等）
多 Agent 并行写代码时，最打断心流的是反复切窗口看进度、点命令授权：
* **独立副屏批阅权限**：旧手机立在屏幕下方，Agent 触发高风险命令时直接高亮弹出命令原文、工作目录、**会话摘要**与**实时倒计时**，伸手点 **「允许 / 始终放行 / 拒绝 / 转电脑」**，主屏编码与阅读不被打断。
* **多审批自由切换 & 长命令防跳顶**：多路 Agent 并发触发审批时，顶栏自动出现 **`‹ 1/3 ›`** 快捷切换，且采用增量局部刷新，手指滑动阅读长命令绝不跳回顶部。
* **智能免打扰 + 高危防手滑**：自动放行沙盒内的常规安全操作，只拦截突破沙盒（`BypassSandbox`）或需要人工拍板的命令；常用同类命令点一次 **「始终放行」** 即记入本地白名单 `allowlist.json`；命中 `rm` / `sudo` / `--force` / `git push` 等高危命令时自动红框标出 `[高危]` 并隐藏「始终放行」按钮。
* **离线自动回退，永不卡死**：手机锁屏或关闭页面超过 8 秒，新请求毫秒级回退电脑弹窗。

### 2. 对普通 Mac 用户与桌面极客
即使不写代码，也能让闲置多年的旧 iPhone / iPad 立刻变身 **无线 Mac 多点触控板 + 桌面副屏**：
* **接近原生 Mac 触控板的手势**：单指移动/点击/双击、双指平滑自然滚动/右键、**三指上滑调度中心 / 下滑应用窗口 / 左右切换桌面**、**四指张开显示桌面 / 捏合聚焦搜索**。
* **专为小屏打磨的单手拖选**：底部内置 `左键` | `按住拖选（一键锁定）` | `右键`，哪怕在 4.7 寸的 iPhone 7 上也能单手拖选文字、框选文件、拖移窗口。
* **多机型自适应 & iPad 冲突提示**：使用 `clamp()` 流体布局与安全区适配，横竖屏均清晰无截断；自动识别 iPad 并给出一次关闭系统四指手势的引导提示。
* **纯本地隐私安全**：零云端、零账号、零第三方包，所有数据仅在你的局域网内流转。

---

## 我们的独特功能与配置方式

### 实机效果一览（iPhone 7 · iOS 15.8）

| Home 横屏（时钟 + 网易云音乐 + 硬件监控） | AI 实时拦截审批弹窗（Antigravity / Codex） |
| :---: | :---: |
| <img src="./assets/home-landscape.jpg" alt="Home 横屏效果" width="420" /> | <img src="./assets/ai-approval-live.jpg" alt="AI 审批拦截实机效果" width="420" /> |

| Home 竖屏 | AI 竖屏 | Shortcuts 3×4 | Mac 触控板 |
| :---: | :---: | :---: | :---: |
| <img src="./assets/home-portrait.jpg" alt="Home 竖屏效果" width="170" /> | <img src="./assets/ai-portrait.jpg" alt="AI 竖屏效果" width="170" /> | <img src="./assets/shortcuts-icons.jpg" alt="Shortcuts 原生图标效果" width="170" /> | <img src="./assets/trackpad-portrait.jpg" alt="Mac 触控板效果" width="170" /> |

### 1. 额度 + 审批台 + 活跃会话同屏整合（横竖屏双布局）
推荐将 PhoneBox 精简为 **4 个核心页卡**（`Home` / `AI` / `Shortcuts` / `Trackpad`），并开启 `display.orientation: "auto"` 跟随手机自动旋转：

| 页卡 | 横屏布局（`12 × 6`） | 竖屏布局（`6 × 12`） |
| :--- | :--- | :--- |
| **1. Home** | 左对齐时钟(4×4) + 媒体(4×3) + 内存/VRAM(4×3) + CPU(2×2) + 网络(2×2) | **居中时钟**(6×3) → 媒体(6×3) → 内存/VRAM(6×3) → CPU(3×3) + 网络(3×3) |
| **2. AI（三合一）** | 左侧纵向双环配额 `quotaring`（上 Antigravity 3×3 + 下 Codex 3×3）+ 右上 **审批台(9×4)** + 右下 **活跃会话(9×2)** | 顶部左右双环配额(各 3×3) → 中间 **审批台(6×6，自动切 2×2 大按钮)** → 底部会话(6×3) |
| **3. Shortcuts** | `12 × 6`（**4 列 × 3 行**，12 个分类快捷按钮） | `6 × 12`（**3 列 × 4 行**，竖屏专属组件） |
| **4. Trackpad** | `12 × 6` 100% 满宽触控板（靠底部圆点切页） | `6 × 12` 满屏触控板 |

* **AI 审批台嵌入地址**：在 PhoneBox 添加 `Custom HTML` 组件，URL 填 `https://<Mac局域网IP>:8769/?embed=1`，**开启 `transparent`（无卡片背景）**消除外层直角嵌套，并勾选 `swipe` 支持横向滑动切页。
* **横竖屏差异化小技巧**：利用 PhoneBox 的 `landscapeHidden: true` + `upright: null`，可以为同一页卡分别配置横屏版与竖屏版组件（例如 Home 页横屏左对齐时钟 / 竖屏居中时钟，Shortcuts 页横屏 4×3 / 竖屏 3×4）。
* **Ping 丢包优化**：国内网络建议在 PhoneBox `Ping` 设置中将默认目标 `1.1.1.1` 改为 `223.5.5.5`（阿里 DNS）。
* **全平台音频同步**：在 Mac 上执行 `brew install nowplaying-cli` 并重启 PhoneBox，即可同步网易云音乐、QQ 音乐、浏览器视频等所有接入 macOS 控制中心的播放源。

### 2. 自定义快捷 App 启动与原生 macOS 高清图标提取
PhoneBox 默认快捷按钮对部分 macOS 应用只能显示通用图标或 Emoji。你可以直接提取本机 `.app` 的原生高清图标并上传：

1. **自定义打开方式**：
   * 常规 App：`cmd: "open"`，`args: "-a \"Google Chrome\""`（同理适用于 `Antigravity`、`WeChat`、`iTerm`、`Clash Verge` 等）；
   * 特殊封装的桌面端（如 OpenAI Codex 桌面端封装在 `ChatGPT.app` 内，Bundle ID 为 `com.openai.codex`）：`cmd: "open"`，`args: "-a \"/Applications/ChatGPT.app\""` 或 `"-b com.openai.codex"`。
2. **用 macOS 自带 `sips` 提取原生高清 PNG 图标**：
   ```bash
   # 示例：提取 Antigravity 原生 128x128 PNG 图标
   sips -s format png -z 128 128 "/Applications/Antigravity.app/Contents/Resources/icon.icns" --out antigravity.png
   ```
   然后在 PhoneBox 设置页 `快捷键 → 对应按钮 → 自定义图标 → 上传` 选中生成的 `.png`（或调用 `/api/settings/shortcut-icon?id=<id>` 批量上传），即可获得媲美原生 Dock 的 4×3 快捷按键台。

### 3. Mac 原生多点触控板配置
* 在 PhoneBox 第 4 页添加 `Custom HTML` 组件，URL 填 `https://<Mac局域网IP>:8769/trackpad`，同样**开启 `transparent`（无卡片背景）**以呈现统一的 `18px` 暗黑圆角卡片；
* 在 macOS `系统设置 → 隐私与安全性 → 辅助功能`（macOS 27+ 归类于 `设备控制和数据访问`）中打开 **`Python.app`** 开关，重启服务即可丝滑控鼠标。

---

## 快速安装与卸载（macOS）

```bash
git clone https://github.com/Rabbitmeaw/ideck-mac.git
cd ideck-mac
chmod +x install.sh uninstall.sh
./install.sh
```

* **独立使用（不依赖 PhoneBox）**：在 iPhone / iPad Safari 打开 `http://<Mac局域网IP>:8768/`（审批台）或 `/trackpad`（触控板），点分享 →「添加到主屏幕」即可全屏运行。
* **HTTPS 内嵌 PhoneBox**：首次使用前，先用手机 Safari 直接打开一次 `https://<Mac局域网IP>:8769/` 点「继续访问」信任本地证书。
* **卸载后台服务**：运行 `./uninstall.sh`。

---

## 接入 AI 审批 Hook 与其他脚手架改造建议

### 已原生内置适配
* **Antigravity**（`~/.gemini/config/hooks.json`）：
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
* **Codex**（`~/.codex/hooks.json`）：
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

### 其他 AI 脚手架（Claude Code / Kimi Code / MiniMax Code / OpenCode / DSH 等）改造建议

`server.py` 的审批接口本质只是一个极简的本地同步 HTTP 网关（接收 JSON → 推给手机等待点击 → 返回 `allow` / `deny` / `ask`），其他工具可以按自身机制任选以下 3 种方式低成本接入：

1. **原生支持 Hook 的工具（如 Claude Code / OpenCode / Cursor）**：
   * **Claude Code**：其 `~/.claude/settings.json` 的 `PermissionRequest` Hook 协议与 Codex 一致，直接将上述 Codex 的 `curl` 命令填入 Claude Code 的 `PermissionRequest` 钩子即可开箱即用；如需在手机上区分徽章颜色，只需在 `server.py` 里新增 `/api/hooks/claude/permission` 路由并在 `index.html` 加一个 `.tag.claude` 样式（不到 10 行代码）。
   * **OpenCode / Cursor 等**：将对应 `PreToolUse` / `BeforeCommand` 钩子的标准输入通过 `curl` 转发到 `http://127.0.0.1:8768/api/hooks/...`，再在 `format_hook_response()` 里按该工具要求的 stdout JSON 字段返回即可。
2. **暂不支持 Hook 的 CLI 脚手架（如 Kimi Code / MiniMax Code / DSH 等）**：
   * **方式 A（Shell 命令拦截包装层）**：把高危命令（如 `git push`、`rm`、`deploy`）或自定义执行脚本包一层 5 行 Bash：执行前先 `curl -s -X POST http://127.0.0.1:8768/api/hooks/antigravity/permission -d '{"toolCall":{"name":"run_command","args":{"BypassSandbox":true,"CommandLine":"..."}}}'`，拿到 `"allow"` 才真正执行，否则中止。
   * **方式 B（MCP 审批工具桥接）**：如果脚手架支持 MCP（Model Context Protocol），可以写一个约 30 行的本地 MCP Server 暴露 `request_mobile_approval(summary, command)` 工具，内部直接 `POST` 到 `http://127.0.0.1:8768/api/hooks/antigravity/permission`，再在 System Prompt / Rules 里约定「执行高危操作前先调用 `request_mobile_approval`」，即可让**任意支持 MCP 的模型或脚手架**无痛接上手机审批台。

---

## 开源协议

本项目采用 **[MITNC-1.0（MIT + NO CLAUDE License）](./LICENSE)**（`SPDX-License-Identifier: LicenseRef-MITNC-1.0`）：对所有普通开发者、研究者与组织均授予标准 MIT 许可权限（可自由使用、修改、分发），但明确排除 Anthropic / Claude 相关实体、爬虫及模型训练使用（详见 [LICENSE](./LICENSE)）。
