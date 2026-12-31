# 读取和核算

建议本机 Python 3.14 及 IANA 时区数据。通常 Python 3.10 以上可处理普通 JSON、SQLite 和 ZIP。若归档只有 zstd 压缩，使用 Python 3.14 读取或在本机补读。Windows 缺时区数据库时在暂存虚拟环境中安装 tzdata。下列示例从 Skill 根目录运行。替换所有占位路径、设备代号、年份、时区与截止值。个人数据目录和成品目录互不包含。

## 已连接设备

先确认用户已经授权的连接方式。设备列表中登录过的手机只说明登录过，不能据此推断本地文件可读。同账号云端同步的手机消息从账号读取一次。手机或平板另有独立数据时，优先使用已有的文件共享、已挂载目录或用户提供的导出。没有个人电脑或授权途径时保留缺口。SSH 仅使用可核实的个人设备别名与已有信任关系。不要自动连接服务器、不扫描网络、不改安全设置。

```sh
umask 077
mkdir -p "$PRIVATE"
python3 -B scripts/devices.py --inventory
python3 -B scripts/devices.py --host "$PERSONAL_HOST" --python python --device PC --year "$YEAR" --tz "$TZ_NAME" --until "$CUTOFF" --out "$PRIVATE/pc.jsonl" --missing 2>"$PRIVATE/pc.log"
```

查看返回的数量和日志。远端脚本通过标准输入执行，不安装软件。若远端无 zstd 且日志有 missing，保留第一次结果，用相同主机及起止条件运行第二次，去掉 --missing，改用全新的输出路径和 --recover-from "$PRIVATE/pc.log"。恢复模式会临时取回清单内指定的压缩会话，使用本机解压。两个结果都作为 --input。已挂载电脑可用 --mounted-home "/Volumes/.../.codex" 代替 --host 与 --python。--inventory 只列本机显式 SSH 别名，不能证明连通性。记录成功、离线、未授权、无数据和读取失败。

## 快速制作

没有全量导出也可以直接开始。先按 [账号采样](chatgpt.md) 读取可核对的聊天和记忆。保留手边实际存在的数据参数。用选定的年份和时区执行一轮。

```sh
python3 -B scripts/run.py prepare --year "$YEAR" --tz "$TZ_NAME" --private "$PRIVATE/run1" \
  --local Mac --input "$PRIVATE/pc.jsonl" --browser "$PRIVATE/browser"
python3 -B scripts/play.py --private "$PRIVATE/run1" --out "$PRIVATE/play.json"
```

第二条命令可选，用来核对候选卡片。主数据源仅有 ChatGPT 时，在第二条命令末尾加 `--source chatgpt`。没有可靠时刻，或只够做三段小故事时，照 [JSON 生成说明](../web/guide.txt) 生成 JSON，在 [粘贴 JSON 页面](https://rikka314.github.io/ai-wrapped/studio/) 本地排版。不要把账号原始档案粘进网页。

## 合并已有导出

```sh
python3 -B scripts/run.py prepare --year "$YEAR" --tz "$TZ_NAME" --until "$CUTOFF" \
  --private "$PRIVATE/run1" --local Mac --input "$PRIVATE/pc.jsonl" \
  --chatgpt "$EXPORT" --browser "$PRIVATE/browser" --require-sources
```

只提供真实存在的路径。--local 是本机中性代号，可配 --home 路径。--input 可重复接受标准化 JSONL。--browser 和 --chatgpt 都可单独使用。--require-sources 核对 Codex、ChatGPT、两者的记忆及多设备是否有读数，缺失时返回非零且保留分析文件，不能代替逐项核对。必要时继续制作标注缺口的预览。另可用 --terms 提供由公开短语组成的 JSON 数组用于词云，避免身份、账号和私人专名。

核对 read-status.json 及各远端日志。看 metrics.json 的 observed、sources、excluded、quarantined_minutes 和 memories。检查代表性的原文和最大峰值，尤其留意自动化批量写入。selection.json 是每月每来源均匀抽取的短句索引，evidence.json 是本次可用原文；均为私密材料。记忆时间是文件或页面快照时间。按时区统一归年，截止值不包含在内。未知时间保留为阅读样本，只用 chatgpt/dated 做 ChatGPT 年度时序。记忆与旧报告摘录不进入正式消息数。

Codex 优先使用只读历史数据库的文字条目，未覆盖的会话回退到会话文件与归档。已识别的工具、自动活动、子任务、客户端自动化和进度更新会过滤，旧客户端仍可能包含粘贴材料或中间回复。消息按来源、会话和稳定消息标识去重。无稳定标识时依赖时间与文本，不能由相似措辞判定同一条。每台设备单分钟达到 100 条，且横跨多会话或有至少 8 条用户输入时保守隔离整分钟，包括同期可能存在的真实发言。逐次复核并解释。输入总量和问题数量分开。字符数为清理后非空白字符，含粘贴内容。选词频次按包含该词的消息条数计算，去掉网址和代码围栏，允许不同词重叠。

## 补全与重跑

使用新目录 run2。复用已核对设备快照和网页摘录，追加官方 ZIP 或新设备。更新有变化的设备快照时以新快照替换旧快照，避免重复。以新的截止点重跑时同步刷新其余来源或明确各自截止点。对照两次 metrics.json。原网页引文可按同会话唯一原文重绑，歧义或被编辑的句子需回看后重选。检查旧摘录是否可升级到新账号证据，改写原样本说明和所有依赖数字的文案。不要将一次覆盖检查写成永久保证。
