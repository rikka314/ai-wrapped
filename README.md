<p align="center">
  <a href="https://rikka314.github.io/ai-wrapped/"><img src="docs/media/cover.png" alt="AI Wrapped 纸飞机特刊 · 这一年，你问了什么？" width="100%"></a>
</p>
<p align="center">
  <b><a href="https://rikka314.github.io/ai-wrapped/#start">用 Agent 制作</a>　　 <a href="https://rikka314.github.io/ai-wrapped/demo/">读 12 屏样刊</a>　　 <a href="https://rikka314.github.io/ai-wrapped/short/">读 6 屏短篇</a>　　 <a href="https://rikka314.github.io/ai-wrapped/share/">分享邀请卡</a></b>
</p>

# AI Wrapped　纸飞机特刊

年初随口问过的那个问题，后来有下文了吗？

**一个给 Codex 等本地 Agent 用的 Skill。** 让 Agent 核对这一年可读的对话与记忆，找到值得重读的几句话，为你写一封信。最后拿到一个能断网翻阅、能在手机上拆信的 **Report.html**。

## 从一个网址开始

打开 [年报展示页](https://rikka314.github.io/ai-wrapped/)，点「用 Agent 制作」，选好年份和封面，再点「复制给 Agent」。把请求粘贴到能读写文件并运行 Python 的 Agent 工作区。首次使用可以让 Agent 从页面获取并检查安装包。普通聊天窗口无法运行此 Skill。

已经装好时，在 Codex 里说一句就够了。

> 用 $ai-wrapped 读取 https://rikka314.github.io/ai-wrapped/ 的纸飞机模板，回顾我已授权的 2026 年 AI 对话和记忆，保留私人信与明信片，直接给我离线 Report.html。

**网址也是模板来源。** 生成脚本从同一页取得年报框架、封面、月度图、问答页、信纸、明信片与 CSS，逐项校验后嵌入文件。网站更新纸张和文字配色时，兼容的安装版会同步采用通过对比度检查的新色值。交互脚本随 Skill 安装。网络不可用或版本不一致时，使用随包附带的同版模板。打开成品不再加载网站资源。

## 给这一年选一片天

<p align="center">
  <a href="https://rikka314.github.io/ai-wrapped/demo/#cover-dawn"><img src="docs/media/dawn.png" width="31%" alt="晨光 · 看朱红太阳从山脊升起"></a>
  <a href="https://rikka314.github.io/ai-wrapped/demo/#cover-dusk"><img src="docs/media/dusk.png" width="31%" alt="晚霞 · 飞过紫色山脊"></a>
  <a href="https://rikka314.github.io/ai-wrapped/demo/#cover-night"><img src="docs/media/night.png" width="31%" alt="星夜 · 把纸飞机折进月光里"></a>
</p>
<p align="center">
  <a href="https://rikka314.github.io/ai-wrapped/#cover-dawn">用晨光</a>　　 <a href="https://rikka314.github.io/ai-wrapped/#cover-dusk">用晚霞</a>　　 <a href="https://rikka314.github.io/ai-wrapped/#cover-night">用星夜</a>
</p>

点图看整张封面。选好后，网站会把封面选择写在链接末尾。Agent 将这个网址传给生成脚本的 `--cover` 参数，从网页读取对应的样式。选项在本地解析，年份和对话不会写入链接。内页沿用同一套排版，最后一张明信片保持统一。

## 两份虚构样刊

<p align="center">
  <a href="https://rikka314.github.io/ai-wrapped/demo/#s5"><img src="docs/media/exchange.png" width="24%" alt="选择四月，重读当时的问答"></a>
  <a href="https://rikka314.github.io/ai-wrapped/demo/#s9"><img src="docs/media/clock.png" width="24%" alt="猜最常发言的小时，抽一张回忆"></a>
  <a href="https://rikka314.github.io/ai-wrapped/demo/#s11"><img src="docs/media/letter.png" width="24%" alt="给明年春天的小满"></a>
  <a href="https://rikka314.github.io/ai-wrapped/demo/#s12"><img src="docs/media/card.png" width="24%" alt="寄一张年度明信片"></a>
</p>

**[一颗籽，两次春天。](https://rikka314.github.io/ai-wrapped/demo/)**　小满从一颗番茄籽聊到一本小书。有足够的日期和时刻时，可以逐月翻看原话，切换双方词云，猜一个小时，抽取不重复的回忆。试试[点亮星图](https://rikka314.github.io/ai-wrapped/demo/#s8)。

**[按月翻看问答](https://rikka314.github.io/ai-wrapped/demo/#s5)**　四月那句「发芽了！」，当时收到了什么回答？Agent 会把同一会话中的相邻原话排到信纸上。无法核实回答的月份，只留提问。没有脚本的预览器也能读到所有选段。

**[翻到月度图](https://rikka314.github.io/ai-wrapped/demo/#s3)**，拖到四月，切换 Codex 和 ChatGPT。两条时间线停在同一个月，各自统计你写下的消息，并标出两边都有发言的天数。只有一边有日期时只画一张图。

**[一张纸，飞了两次。](https://rikka314.github.io/ai-wrapped/short/)**　小舟只有三段没有时间戳的对话。短篇把它们折成六屏，保留当时的原话、星图、来信和明信片，跳过没有依据的全年数字。

滑动、点箭头或用方向键翻阅。手机静态预览和 PDF 会展开信纸。最后一页点明信片可以放大，直接点右下角二维码可以单独看大码。两份样刊都使用虚构对话。

## 安装

[下载独立 Skill 包](https://rikka314.github.io/ai-wrapped/ai-wrapped.zip)　·　[校验文件](https://rikka314.github.io/ai-wrapped/ai-wrapped.zip.sha256)　·　[查看 Skill](SKILL.md)　·　[Codex 安装目录说明](https://developers.openai.com/codex/skills/)

将压缩包中的 `ai-wrapped` 目录解压到 `~/.agents/skills/`，确保 `~/.agents/skills/ai-wrapped/SKILL.md` 存在。如果已经安装，先备份并核对本地修改。其他 Agent 请按各自的本地 Skill 加载规则安装。需要支持读取 `SKILL.md`、本地文件与脚本执行。

```sh
cd "$HOME/.agents/skills/ai-wrapped"
python3 -B scripts/run.py doctor --html-only
```

Python 3.10 及以上和时区数据即可制作离线 HTML。部分压缩归档建议 Python 3.14。要另存 PDF、信件、封面和分享卡或运行浏览器验收，另需 Node.js、Playwright 和 Chrome 或 Chromium。去掉 `--html-only` 即可自检这些能力。自检不读取聊天记录。

## 什么会被读到

- **按授权核对**　本机 Codex、其他可访问的个人设备、ChatGPT 的对话原文及独立记忆分别检查。账号登录过某台设备，并不保证 Agent 可以读取其中的文件。
- **不用等官方导出**　用已授权的可见记录先出样本版。更多记录到手后，可以保留旧版、重新核算。没有证据的部分会写在数据说明里。
- **个人资料留在工作区**　展示页只提供公开资源，不接收你的聊天。请了解所选 Agent 的数据处理方式。勿把原始档案、私人年报和信公开发布。
- **分享一张图**　最后一屏可保存明信片。核对称号和短句后再分享。二维码和图上网址都指向公开展示页，微信可扫普通网页码。也可直接使用[公共邀请卡](https://rikka314.github.io/ai-wrapped/share/)。[小程序外壳](miniprogram/)为可选项目，默认没有接管二维码。

## 开发与验证

<details>
<summary>重建静态站、模板和安装包</summary>

GitHub Pages 发布 main 的 docs 目录。网站采用静态 HTML、CSS 和 JavaScript。模板源文件在 [assets/](assets/)，安装包由 [明确的文件清单](scripts/doctor.py) 生成。请勿用私人年报刷新网站样刊或仓库插图。

```sh
python3 -B web/site.py
python3 -B web/demo.py
node web/artwork.cjs
python3 -B -m unittest discover -s tests
node scripts/interaction.mjs docs/demo/index.html
node scripts/interaction.mjs docs/short/index.html
node miniprogram/verify.cjs
python3 -m http.server 8643 --bind 127.0.0.1 --directory docs
```

另开终端，运行 `node web/smoke.cjs http://127.0.0.1:8643/`。若 Playwright 在单独的目录中，可将 PW_MODULE_PATH 设为包的绝对路径。只有修改二维码或分享绘制脚本时才需要在上述步骤前使用安装了 qrcode 的 Python 运行 `python3 -B web/qr.py`。修改任何安装包文件后重新运行 web/site.py，确保包、模板和校验文件一致。

</details>

[账号与记忆](references/chatgpt.md)　·　[跨设备核算](references/workflow.md)　·　[写作与验收](references/story.md)　·　[八份年报的灵感](references/inspiration.md)
