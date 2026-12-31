<p align="center">
  <a href="https://rikka314.github.io/ai-wrapped/"><img src="docs/media/cover.png" alt="AI Wrapped 纸飞机特刊 · 这一年，你问了什么？" width="100%"></a>
</p>
<p align="center">
  <b><a href="https://rikka314.github.io/ai-wrapped/">开始制作</a>　　 <a href="https://rikka314.github.io/ai-wrapped/demo/">试玩 12 屏年报</a>　　 <a href="https://rikka314.github.io/ai-wrapped/studio/">粘贴 JSON</a>　　 <a href="https://rikka314.github.io/ai-wrapped/share/">保存分享图</a></b>
</p>

# AI Wrapped　纸飞机特刊

年初随手问过的那个问题，后来有下文了吗？

把一年的对话翻成一本小书。可以从三段摘录开始，也能用 Codex 核对两台电脑的历史，看看哪一个小时最爱提问，哪一句口头禅陪你走得最远。

## 从微信扫一扫开始

打开 [AI Wrapped](https://rikka314.github.io/ai-wrapped/)，点「生成我的年报」选择平时使用的 AI 和要回顾的年份。按页面说明复制指令，发到对应的聊天窗口。

**已经拿到 AI 回复？** [直接粘贴 JSON 生成年报](https://rikka314.github.io/ai-wrapped/studio/)。也可以选择 AI 生成的 .json 文件。网页会在浏览器里排版，生成问答、私人信和分享卡，支持下载离线版本。

| 平台 | 准备记录 |
| --- | --- |
| ChatGPT | 能引用旧对话时可直接开始。想覆盖更多记录时，从「设置 → 数据控制」[导出个人账号数据](https://help.openai.com/en/articles/7260999-exporting-your-chatgpt-history-and-data)。 |
| Gemini | 账号能参考过往聊天时可直接开始。导出时按 [Google 指南](https://support.google.com/gemini/answer/16920332?hl=zh-Hans) 选择「我的活动记录」里的「Gemini 应用」。 |
| DeepSeek | 先在「设置 → 数据管理」[导出所有历史对话](https://cdn.deepseek.com/policies/zh-CN/deepseek-privacy-policy.html)。 |
| 其他 AI | 需要支持导出对话，并能读取你提供的记录。 |

走导出流程时，先解压，挑出目标年份愿意使用的记录，删去敏感信息。把记录和指令一起发到新的 AI 对话中。网站只接收 AI 整理的年报 JSON。若模型提示资料不足，补充材料后再生成。格式有误时可复制修复指令，回原对话请 AI 修正。

### 可选的微信小程序

海报二维码直接打开网页，无需开通小程序。仓库另附[单页小程序工程](miniprogram/)，在具备条件时可以直接显示同一个网站。要让微信接管扫码跳转，需要具备权限的小程序及通过校验的域名，并在微信后台发布小程序和二维码规则。详细步骤见[接入说明](miniprogram/README.md)。

## 在这本小书里

<p align="center">
  <a href="https://rikka314.github.io/ai-wrapped/demo/"><img src="docs/media/seed.png" width="24%" alt="从一颗种子的提问开始"></a>
  <a href="https://rikka314.github.io/ai-wrapped/demo/#s9"><img src="docs/media/clock.png" width="24%" alt="猜发言最多的小时，抽回忆盲盒"></a>
  <a href="https://rikka314.github.io/ai-wrapped/demo/#s11"><img src="docs/media/letter.png" width="24%" alt="给下一年留一封信"></a>
  <a href="https://rikka314.github.io/ai-wrapped/demo/#s12"><img src="docs/media/card.png" width="24%" alt="寄出一张年度明信片"></a>
</p>

[《一颗籽，两次春天。》](https://rikka314.github.io/ai-wrapped/demo/) 是一份虚构年报。种番茄的人给果实写了日记，做了网页，最后想把网页印成书。滑动或用方向键翻页，试着点亮夜空。

- **翻到某个月**　从当时说过的一句话，看到一个念头的来处。
- **你说，AI 回**　切换双方词云。展开话题轨迹，看每一季最常出现的主题。
- **猜一个小时**　先选你觉得最常发言的时段，揭晓后逐小时查询。
- **抽一张回忆**　找最长的一来一回、重返旧话题的跨度和双设备活跃日。每轮不会抽到重复卡。
- **[拆开一封信](https://rikka314.github.io/ai-wrapped/demo/#s11)**　把今年的一个小问题寄给明年的自己。旧信可以原文保留。手机静态预览和 PDF 会直接展开信纸。
- **寄给下一位**　独立分享图写上年度称号、短句和公开入口。图上印有展示页的完整网址，微信扫码可打开同一页。分享图直接嵌入年报，即使预览器关掉了脚本，也能看到完整的明信片。

不同 AI 的权限和输出能力各异。聊天版由模型生成 JSON，再由网页排版。更多统计互动可通过本地 Codex 模板制作。[读一读 8 份年度报告带来的灵感](references/inspiration.md)

## Codex

把下面这段发给 Codex 安装。

```text
请从 https://github.com/rikka314/ai-wrapped 安装仓库根目录的 ai-wrapped Skill 到我的用户技能目录。检查 SKILL.md 以及 scripts、assets、references、agents、docs/share.js 和 web/guide.txt 是否齐全，并验证可发现。
```

安装后，在希望存放私人年报的工作区发出请求。

```text
用 $ai-wrapped 给我做一份今年的个人年报。
检查我本机的 Codex、已授权的其他个人电脑、ChatGPT 可见的聊天和独立记忆。
不用等官方导出，标明来源和缺口。生成离线互动网页、PDF 和独立分享卡。
```

<details>
<summary><b>手动安装与本地验证</b></summary>

在 macOS 或 Linux 中，首次安装可使用以下命令。已有同名 Skill 时先核实原目录和本地修改。

```sh
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/rikka314/ai-wrapped.git "$HOME/.agents/skills/ai-wrapped"
cd "$HOME/.agents/skills/ai-wrapped"
python3 -B -m unittest discover -s tests
```

常规分析使用 Python 3.10 或更高版本。压缩归档建议 Python 3.14。导出 PDF、PNG 和交互测试使用 Node.js、Playwright 与 Chrome 或 Chromium。Python 仅读取和生成 HTML 时无需浏览器依赖。

</details>

<details>
<summary><b>开发与维护网站</b></summary>

Pages 从 main 分支的 docs 目录发布，线上无构建步骤。静态网页不需要 API 密钥或后端服务。改动后按需运行以下命令。

```sh
python3 -B web/site.py
python3 -B web/demo.py
python3 -m http.server 8643 --bind 127.0.0.1 --directory docs
```

另开终端，在可加载 Playwright 和本机 Chrome 的环境里运行。

```sh
node web/artwork.cjs
node web/smoke.cjs http://127.0.0.1:8643/
node scripts/interaction.mjs docs/demo/index.html
```

修改指令请编辑 web/guide.txt，选择流程逻辑位于 web/site.source.js。运行 web/site.py 生成发布文件。分享卡源码位于 web/share.source.js。改动后先在隔离环境安装 Python 的 qrcode 包，运行 `python3 -B web/qr.py`，再重建示例和插图。公开示例只读取 [内置的虚构园艺故事](web/demo.py)，不要替换为私人输入。

</details>

## 哪些资料会被看见

网站公开的是指南、示例和工具。打开网页时浏览器会请求静态资源，网站在浏览器本地处理年报 JSON，不把粘贴内容发送给项目。你另行发给 AI 的材料由所选服务处理。复制指令不会授予 AI 账号访问权。

**完整 HTML、PDF 和统计文件请留给自己。** 原文、记忆、导出包和临时证据始终保存在代码仓库之外。想公开分享时，先检查 PNG 中的称号和短句，也可以改用[没有个性化内容的邀请卡](https://rikka314.github.io/ai-wrapped/media/share.png)。

[Skill 说明](SKILL.md)　·　[账号与记忆](references/chatgpt.md)　·　[设备与统计](references/workflow.md)　·　[撰稿与验收](references/story.md)　·　[粘贴 JSON](https://rikka314.github.io/ai-wrapped/studio/)
