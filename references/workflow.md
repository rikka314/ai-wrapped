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

第一条命令还会生成仅供 Agent 编辑的 draft.html。先检查 coverage.json，按来源区分用户发言、有日期的原文、有可靠时刻的发言、覆盖月份和记忆。gaps 显示没有证据的部分。export_observed 只说明存在导出里的用户原话，不代表全量。个人文件均留在权限受限的工作区，不能放在 Git 仓库、网站或安装目录中。每次准备和导出都使用新目录。

第二条命令可选，核对候选卡片时使用。以 ChatGPT 为主时在末尾加 `--source chatgpt`。只有摘录时用 `prepare --edition short`，不计算时段和排名。默认自动选择有时刻记录较多的来源。要另选一版，使用同一批已核对的证据生成新稿。

```sh
python3 -B scripts/run.py draft --private "$PRIVATE/run1" --edition short --out "$PRIVATE/short.html"
```

脚本会从长消息的前 4096 个字符中寻找完整短句，优先保留疑问句。每条消息最多贡献一条候选。选材前请回原文检查上下文。若找不到三段合适的原话，先查已经保存的证据，手动挑选可核实的连续原句加入私人索引，再运行 draft。保留原 id、conversation 和日期。没有足够记录时说明缺口。按 [撰稿与验收](story.md) 完成 HTML。

## 合并已有导出

```sh
python3 -B scripts/run.py prepare --year "$YEAR" --tz "$TZ_NAME" --until "$CUTOFF" \
  --private "$PRIVATE/run2" --local Mac --input "$PRIVATE/pc.jsonl" \
  --chatgpt "$EXPORT" --browser "$PRIVATE/browser" --require-sources
```

只提供真实存在的路径。--local 是本机中性代号，可配 --home 路径。--input 可重复接受标准化 JSONL。--browser 和 --chatgpt 都可单独使用。--require-sources 核对 Codex、ChatGPT、两者的记忆及多设备是否有读数，缺失时返回非零且保留分析文件，不能代替逐项核对。必要时继续制作标注缺口的预览。另可用 --terms 提供由公开短语组成的 JSON 数组用于词云，避免身份、账号和私人专名。

核对 read-status.json 及各远端日志。看 metrics.json 的 observed、sources、excluded、quarantined_minutes 和 memories。检查代表性的原文和最大峰值，尤其留意自动化批量写入。selection.json 是每月每来源均匀抽取的短句索引，evidence.json 是本次可用原文；均为私密材料。记忆时间是文件或页面快照时间。按时区统一归年，截止值不包含在内。未知时间保留为阅读样本，只用 chatgpt/dated 做 ChatGPT 年度时序。记忆与旧报告摘录不进入正式消息数。

Codex 优先使用只读历史数据库的文字条目，未覆盖的会话回退到会话文件与归档。已识别的工具、自动活动、子任务、客户端自动化和进度更新会过滤，旧客户端仍可能包含粘贴材料或中间回复。消息按来源、会话和稳定消息标识去重。无稳定标识时依赖时间与文本，不能由相似措辞判定同一条。每台设备单分钟达到 100 条，且横跨多会话或有至少 8 条用户输入时保守隔离整分钟，包括同期可能存在的真实发言。逐次复核并解释。输入总量和问题数量分开。字符数为清理后非空白字符，含粘贴内容。选词频次按包含该词的消息条数计算，去掉网址和代码围栏，允许不同词重叠。

## 补全与重跑

同一个 ChatGPT 消息标识有时会出现在多段导出会话中。只有角色、精确时刻和文字也一致时，跨会话只计一次，并保留它在各会话中的归属。若标识相同而时刻或内容不同，分开计数并分配独立的引文标识。只有日期或时间未知时不做跨会话自动合并。read-status.json 记录导入时的数量，正式统计以 metrics.json 清理后的数字为准。excluded 的 shared_user 与 shared_assistant 是合并掉的条数，reused_export_ids 是对应多个不同事件的原始标识数。

使用新目录 run2。复用已核对设备快照和网页摘录，追加官方 ZIP 或新设备。更新有变化的设备快照时以新快照替换旧快照，避免重复。以新的截止点重跑时同步刷新其余来源或明确各自截止点。对照两次 metrics.json。原网页引文可按同会话唯一原文重绑，歧义或被编辑的句子需回看后重选。检查旧摘录是否可升级到新账号证据，改写原样本说明和所有依赖数字的文案。不要将一次覆盖检查写成永久保证。
