# Video Download

一个面向 Codex 的社交平台视频下载 Skill，统一处理抖音、小红书、B站、TikTok、YouTube、Twitter/X、Instagram 等链接。

> 本页面向 GitHub 用户。Codex 的完整工作流和唯一操作规范请查看 [SKILL.md](./SKILL.md)。

## 支持平台

| 平台 | 下载方式 |
| --- | --- |
| 抖音、小红书、B站 | Playwright 抓取视频流 |
| TikTok | 浏览器 CDP，失败时回退 tikwm/yt-dlp |
| YouTube、Twitter/X、Instagram 及其他站点 | yt-dlp |

下载结果默认保存到 `~/Downloads/`。B站建议先登录，否则通常只能获取较低画质。

## 安装

需要 Python 3.10 或更高版本：

```bash
git clone https://github.com/Frully/video-download.git \
  "${CODEX_HOME:-$HOME/.codex}/skills/video-download"
cd "${CODEX_HOME:-$HOME/.codex}/skills/video-download"
python3 ./scripts/setup.py all
```

安装脚本会创建项目内的 `.venv`，安装 Python 依赖及匹配的 Playwright Chromium。FFmpeg/ffprobe 属于系统依赖，不会被静默安装；缺失时脚本会给出适合当前系统的修复提示。

## 使用

在 Codex 中：

```text
使用 $video-download 下载这个视频：<分享链接>
```

也可以直接运行：

```bash
# 检查环境
.venv/bin/python ./scripts/download.py doctor all

# 下载视频
.venv/bin/python ./scripts/download.py "<分享文本或链接>" "可选文件名.mp4"
```

B站登录与 TikTok CDP 等完整流程请查看 [SKILL.md](./SKILL.md)。

## 隐私与本地状态

- 登录 Cookie 保存到 `~/.config/video-download/`，不会写入仓库。
- 下载文件、Cookie、虚拟环境及本地配置已通过 `.gitignore` 排除。
- 安装脚本不会自动调用 Homebrew、APT 或 winget 等系统包管理器。

## 许可证与来源

本项目采用 [MIT License](./LICENSE)。项目来源及本地修改说明见 [NOTICE](./NOTICE)。
