# 照片看展年鉴

从自己的照片整理一年的看展行程。这个 Codex Skill 能按拍摄时间分组，结合展墙、目录、可选定位与展讯核对展名，再统计看展天数、场馆、到馆次数、常设展与特展。也可以单独离线查展。

## 用 Git 安装

macOS 或 Linux 终端

```sh
git clone https://github.com/AITuring/photo-exhibition-log.git "${CODEX_HOME:-$HOME/.codex}/skills/photo-exhibition-log"
```

Windows PowerShell（默认 Codex 目录）

```powershell
git clone https://github.com/AITuring/photo-exhibition-log.git "$HOME\.codex\skills\photo-exhibition-log"
```

若已用 ZIP 安装，先将旧目录移到 skills 目录外备份。重新打开 Codex，新建对话，输入下面的请求，换成自己的年份和目录。

> 用 $photo-exhibition-log 统计我在 2026 年看过的展览。只看「我的照片」下的子文件夹，跳过根目录散图。按日期和场馆核对展名，同展多次只计一个展，待核的列出样片编号。给我一份展览列表和各馆到访次数。

## 环境与隐私

- 需要 Git、Python 3.9 或更高版本。查展和统计只用 Python 标准库。Windows 可将下文的 python3 换成 py -3。
- 扫照片还需要 [ExifTool](https://exiftool.org/)，macOS 可用 `brew install exiftool`。用 `exiftool -ver` 检查是否可用。
- 选用 macOS Vision 中文 OCR 需要 Swift 工具链。其他系统可用本地 OCR 或人工复核。照片没有展牌、时间不准或多展混拍时，须结合样片判断。
- 本地脚本无需登录，不改原片。GPS 默认关闭。把输出放在仓库外。private.json、samples.jsonl 和 OCR 结果含个人信息，勿上传。使用在线模型看图前请确认允许分享对应内容。

## 不打开 Codex 也能查展

在仓库目录下运行

```sh
python3 scripts/exhibits.py find --museum 辽博 --date 2026-01-22 --strict
python3 scripts/exhibits.py find --city 上海 --q 八大山人 --year 2026
python3 scripts/exhibits.py find --museum 故宫 --q 典则
```

默认日期查询会提示冲突。加 `--strict` 只看展期明确且当天在展的记录，会漏掉部分常设展。展讯命中只作为候选，不能证明参观过。

[离线索引](references/catalog.csv) 截至 2026-12-24 共 21,763 条候选，汇集 Gallery、Museum 和 Watermark 的展讯目录。不同来源有重叠，覆盖范围随年份变化。未收录的展可查馆方公告，或追加自己的 CSV、JSON。详见 [核对方法](references/method.md) 与 [完整流程](SKILL.md)。

## 更新

在克隆的仓库目录中运行 `git pull --ff-only`，即可同步已发布的脚本和索引。
