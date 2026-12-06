# AGENTS.md

面向 AI 编码代理的仓库指南。本文档描述本仓库（`Yukkuri-Mandarin/`，即 git 仓库根）的结构、常用命令、架构与编码规范，帮助代理高效、正确地开展工作。

> 本文档对应 **3.0**。2.0 的 `(yinjie, tone)` 表与按声调存假名的数据库已经废弃；1.0 的 `core.py`、`database.py`、`database_mngr.py`、`generate_gana.py`、`generate_table.py` 等模块早已删除。如果看到旧文档或旧代码片段，以本文档和 `yukkurimandarin/` 下的实际代码为准。

---

## 1. 项目概述

**Yukkuri-Mandarin（油库里普通话）** 是一个使用日语假名（五十音）模拟拼读现代汉语普通话的 Python 包，发布在 PyPI（`yukkuri-mandarin`）。

- 核心功能：将中文句子或拼音序列转换成"伪日本语"（假名拟音），并用音声记号（`'`、`/`、`っ`）标记高低音、模拟普通话声调。
- 输出可供 AquesTalkPlayer、油库里MovieMaker4（YMM4）等支持音声记号的工具合成中文油库里语音。
- 附带拼音数据库管理：内置只读库 + 用户自维护的可写库，支持 CSV / XLSX 导入导出与按规则重建。
- 包名（PyPI）：`yukkuri-mandarin`；导入名：`yukkurimandarin`。
- 当前版本：**3.0.1**（以 `pyproject.toml` 为准）。要求 Python `>=3.9,<4`。

## 2. 技术栈与依赖

- 构建/打包：uv（`uv_build` 构建后端），配置见 `pyproject.toml`；依赖锁定用 `uv.lock`。
- **必需依赖**：`pypinyin>=0.54.0`。
- **可选依赖**（在函数内部懒加载，缺失时降级或抛 `MissingDependencyError`，不要在模块顶层直接 import）：
  - `jieba>=0.42.1`：分词，仅用于多音字消歧。
  - `openpyxl>=3.1.5`：Excel（xlsx）导入导出。
  - 安装：`pip install yukkuri-mandarin[all]` / `[jieba]` / `[openpyxl]`。
- 开发依赖：`pytest>=8.4.1`、`flake8>=7.0.0`、`pyright>=1.1.414`（`[dependency-groups] dev`）。
- `uv.lock` 是唯一的依赖锁定文件；不再维护 `requirements.txt` / `poetry.lock`。

## 3. 常用命令

```bash
# 同步开发环境（含可选与测试依赖）
uv sync --all-extras

# 运行全部测试
uv run pytest

# 运行单个测试文件
uv run pytest tests/test_sandhi.py

# lint（与 CI 一致）
uv run flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics
uv run flake8 . --count --exit-zero --max-complexity=10 --max-line-length=127 --statistics

# 类型检查
uv run pyright

# 检查 README / docs 的仓库内链接与锚点
uv run python tools/check_docs.py

# 构建发行文件（生成到 dist/）
uv build

# 按默认音节表重建数据库（输出到指定路径；默认 yinjie_database.db）
uv run python -m yukkurimandarin.tools.build_db out.db --overwrite
```

本地 `uv run` 会在仓库根使用 `.venv/`；`.flake8` 已排除 `.venv`、`dist`、`build` 与 `yukkurimandarin1-bak` / `yukkurimandarin2-bak`。

## 4. 仓库结构

```text
Yukkuri-Mandarin/
├── pyproject.toml            # 项目元数据、依赖、uv_build、pytest 配置
├── uv.lock                   # 依赖锁定（uv 生成）
├── .flake8                   # flake8 配置（排除 .venv、dist、backup 等）
├── README.md                 # 项目说明（简体中文）
├── LICENSE                   # MIT
├── AGENTS.md                 # 本文件
├── .github/workflows/
│   ├── CI.yml                # PR 到 main：flake8 + 文档链接 + Pyright + pytest（3 OS × Python 3.9–3.14）
│   └── CD.yml                # PR 合并到 main：发布 PyPI 与 GitHub Release
├── docs/                     # 中文文档
│   ├── usage.md              # 使用方法
│   ├── installation.md       # 安装方法
│   ├── database-mngr.md      # 拼音数据库管理
│   ├── phonology.md          # 语音学原理
│   ├── CHANGELOG.md          # 更新日志（发版必须更新）
│   └── Asset/                # 图片素材
├── yukkurimandarin/          # 源码包（导入名）
│   ├── __init__.py           # 公共导出与 __version__
│   ├── api.py                # 公共入口：Converter / text_convert / pinyin_convert
│   ├── chars.py              # 字符分类、汉字/数字判断、假名归一化
│   ├── mora.py               # 拍（Mora）、音高等级、按拍切分
│   ├── segments.py           # Document / Run / Syllable 数据模型与不变量
│   ├── settings.py           # Config / NonHanziModes（frozen dataclass）
│   ├── errors.py             # MissingDependencyError
│   ├── formats.py            # 表格列名（CSV_HEADERS）
│   ├── data/yinjie_database.db  # 内置拼音数据库（SQLite，只读）
│   ├── db/                   # SQLite 层
│   │   ├── connection.py     # 打开连接、只读判定、版本检查
│   │   ├── schema.py         # schema v3（yinjie / onset / rhyme / short），拒绝旧版
│   │   ├── repository.py     # PinyinRepository：增删查改、批量、分块
│   │   ├── models.py         # PinyinEntry(yinjie, onset, rhyme, short)
│   │   ├── transfer.py       # CSV / XLSX 读写（音节,声,韵,短读）
│   │   ├── report.py         # 对齐表格输出
│   │   └── errors.py         # YukkuriDBError 及子类
│   ├── phonology/            # 纯语音学规则（不碰数据库）
│   │   ├── pinyin.py         # pypinyin 包装、声调 → 每拍 H/L
│   │   ├── notation.py       # 音声记号合成：build_moras / render_run
│   │   └── sandhi.py         # 上声 / 不 / 一 的变调
│   ├── pipeline/             # 转换管线
│   │   ├── normalize.py      # 数字转汉字、输入归一化
│   │   ├── hanzi.py          # fill_pinyin / fill_moras
│   │   ├── neutral.py        # 常用轻声词 / 实义“子”覆盖表
│   │   ├── non_hanzi.py      # 非汉字片段处理
│   │   └── assemble.py       # 按句切渲染记号、拼装
│   ├── tablegen/             # 默认音节表与短读表（数据）
│   │   ├── readings.py       # 415 个音节的声/韵 + 34 条短读
│   │   └── table.py          # fill_csv / fill_xlsx（导出默认音节表）
│   └── tools/
│       └── build_db.py       # 按规则重建数据库（CLI）
├── tools/
│   └── check_docs.py         # README / docs 链接与锚点检查
└── tests/
    ├── test_*.py             # 与模块对应的测试（16 个文件）
    ├── conftest.py           # 共享 mock 数据库（固定测试音节表）
    ├── test.py               # 手动计时脚本（勿作为正式测试）
    ├── modify_pydb.py        # 手动重建数据库脚本
    └── test_data/            # 测试数据（*.csv / *.xlsx，被 .gitignore 忽略）
```

## 5. 架构与数据流

### 5.1 公共 API

```python
from yukkurimandarin import (
    Config, Converter, DEFAULT_CONFIG, NonHanziModes,
    PinyinEntry, PinyinRepository,
    text_convert, pinyin_convert, fill_csv, fill_xlsx,
)

text_convert("你好")                      # 便捷入口，每次新建 Converter
text_convert("你好", without_accent=True)
pinyin_convert("ni3 hao3", error="")

with Converter(Config(database="mine.db")) as conv:
    conv.text_convert("你好")             # 复用连接与分词器
```

- `text_convert(sentence, *, without_accent=False, config=DEFAULT_CONFIG, tokenizer=None)`：单次转换。
- `pinyin_convert(sentence, *, error="", without_accent=False, config=DEFAULT_CONFIG)`：拼音序列转换。
- `Converter(config=DEFAULT_CONFIG, tokenizer=None)`：持有懒加载的数据库连接与分词器，是上下文管理器；批量调用时复用。
- 顶层 `text_convert` / `pinyin_convert` 每次调用会新建 `Converter`（随之打开一次数据库）；默认 jieba 分词器是进程内单例。批量转换仍建议复用 `Converter`。
- `Config` 是 frozen dataclass：`non_hanzi: Optional[NonHanziModes]`、`database: Optional[Union[str, Path]]`；用 `dataclasses.replace(DEFAULT_CONFIG, ...)` 派生。
- `NonHanziModes` 的 `global_mode` 可取 `"ignore"` / `"keep"` / `"replace"` / 可调用对象；细分类别（en/ja/pc/other）未指定时回落到全局值。

### 5.2 文本转换管线（`text_convert`）

```text
输入句子
  → normalize_text（阿拉伯数字转汉字、输入归一化）
  → Document.from_text（按字符类别切成 run，并为汉字建立 Syllable 轨道）
  → fill_pinyin（pypinyin TONE3 + neutral_tone_with_five；记录原调；jieba 仅用于分词消歧）
  → sandhi.apply（连读上声 → 不 → 一；只改 tone，不动 base_tone）
  → fill_moras（按音节批量查库，把声/韵展开成带 H/L 的拍）
  → assemble（按句切渲染记号；非汉字按 NonHanziModes 处理）
  → 输出
```

- 没有汉字段时，管线跳过 jieba 和数据库，只处理非汉字。
- `fill_pinyin` 在 pypinyin 结果上再套一层 `pipeline/neutral.py` 的词表覆盖：
  常用轻声词的末字改 5，实义“子”改回 `zi3`；语境依赖词默认保持全调。
- `Document` 由若干 `Run(kind, start, end, syl_start, syl_end)` 和全局对齐的 `Syllable(char, syllable, tone, base_tone, moras)` 组成；`kind` 为 `"hanzi"` / `"gana"` / `"latin"` / `"punctuation"` / `"others"`。
- run 必须连续覆盖全文，非汉字段的 `syl_start == syl_end`，汉字段长度等于音节数；这些不变量在构造时校验。
- 变调只在汉字 run 内部生效，run 边界视为停顿（替代 1.0 的 `/0` 哨兵）。
- `without_accent=True` 直接跳过记号步骤（只拼假名，也不产生 `っ`）；`keep` 模式保留下来的原文（如 `a_b`、片假名）不会被改写。
- 跨 run 的音高链：被忽略的空格/非汉字会延续上一段的音高；保留的标点/假名/英文会重置为句首。`pinyin_convert` 遇到未知音节也按新句切处理。

### 5.3 拼音入口（`pinyin_convert`）

- 输入以空白分隔，音节末尾带声调数字；`0` 视作轻声 5（如 `ma0` 等价于 `ma5`）。
- 按音节查库取声/韵，再用与 `text_convert` 相同的规则生成记号；查不到的音节会切断当前句切。
- 标点 `, . ; ?` 按固定表映射（旧行为）。
- `error` 是查不到时的返回值；传 `"keep"` 时保留原音节。

### 5.4 变调规则（`phonology/sandhi.py`）

- 顺序：`apply_third_tone` → `apply_bu` → `apply_yi`；`apply()` 只应对**原始拼音**调用一次，重复调用会叠加“不”的变调。
- 上声：连续上声按旧的机械 2+1 分组（`[3,3] → [2,3]`，`[3,3,3] → [2,2,3]`）。
- “不”：轻声（5）保持；“不+不”保持；否则后字为 4 时读 2，其余读 4。
- “一”：数字语境按位数规则；`V-一-V` 中读轻声（用数词/量词表排除“一步一步”“一年一年”“一百一百”这类非动词重叠）；其余按“后字 4 → 2，否则 4”。
- 已知限制见第 10 节。

### 5.5 数据库

- schema v3：

  ```sql
  CREATE TABLE IF NOT EXISTS pinyin_data (
      yinjie TEXT NOT NULL,
      onset  TEXT NOT NULL,
      rhyme  TEXT NOT NULL,
      short  TEXT NOT NULL DEFAULT '',
      PRIMARY KEY (yinjie)
  ) WITHOUT ROWID;
  ```

  通过 `PRAGMA user_version = 3` 标记版本；**一个音节一行**，存声/韵/短读
  （`short` 为空表示没有短读形）。声调映射与音声记号由代码固定生成，
  不通过数据库暴露。
- 内置库：`yukkurimandarin/data/yinjie_database.db`，415 条。
- **旧版（v2 及更早）数据库不再支持，也不迁移**：打开时直接抛 `SchemaError`，
  提示用 `tools.build_db` 重新生成。
- **内置库是严格的只读资源**：
  - `PinyinRepository.open(None)` 或打开内置路径时强制只读（含硬链接，用 `os.path.samefile` 判断）。
  - `PinyinRepository.create()` 拒绝把内置路径作为输出。
  - 升级/重建内置库必须先生成到临时路径，再手工替换。
- 用户库：`PinyinRepository.open(path)` 可写；`Config(database=...)` 的转换路径默认**只读**打开。
- `create()` 先校验全部记录，再写同目录临时文件，成功后 `os.replace` 原子替换；失败不破坏旧库。
- 不强制 WAL；`create()` 产出的库是默认 `delete` 日志模式。注意：只读打开 WAL 模式的库时，SQLite 仍可能创建 `-wal`/`-shm`。
- 异常：`YukkuriDBError` 为基类；`SchemaError`、`ReadOnlyDatabaseError`、`DatabaseUnavailableError`、`TransferError`。sqlite3 原生异常在仓储/连接边界被包装为 `DatabaseUnavailableError`。

### 5.6 音节表与重建

- `tablegen.readings.READINGS` 是 415 个音节的默认 `(声部, 韵部)`；`SHORT` 是 34 条短轻声。
- `phonology.pinyin.tone_levels(tone, onset, rhyme)` 把声调映射成每拍 H/L；
  `neutral_level(previous_tone)` 决定轻声高低（前字 3 声 → H）。
- `phonology.notation.build_moras(onset, rhyme, tone)` 展开成拍；
  `render_run(groups, without_accent=False, terminal=True)` 在一个句切内合成记号；
  句末 H 后只有两拍的低音段省略末拍 `/`（`H'L/L` → `H'LL`），`terminal=False` 时保留。
- `fill_csv(path=None)` / `fill_xlsx(path=None)` 写默认音节表（415 行，含短读列）；后缀不对会自动修正。
- `tools.build_db`：`python -m yukkurimandarin.tools.build_db [output] [--overwrite]`，生成 415 条记录；拒绝内置路径，失败返回码 1。

## 6. 编码规范

- **语言**：注释与文档字符串使用简体中文；标识符、代码与字符串字面量为英文。
- **类型注解**：全项目使用类型注解；需要前向引用时用 `from __future__ import annotations`。
- **文档字符串**：函数 docstring 采用 `Args:` / `Returns:` / `Raises:`（必要时 `Usage:`）结构。
- **不可变配置**：`Config` / `NonHanziModes` 是 frozen dataclass，不要在运行时改全局配置；需要变体用 `dataclasses.replace`。
- **可选依赖**：在函数内部 `try/except ImportError` 懒加载；缺失时抛 `MissingDependencyError` 或降级，不要在模块顶层直接 import。
- **错误处理**：参数错误抛 `ValueError`，消息为中文；数据库异常使用 `db/errors.py` 中的类型；不要把 sqlite3 原生异常直接暴露给调用方。
- **数据模型**：新增/修改 `Document` 时保持 run 连续、音节对齐等不变量，并在 `segments._validate*` 中校验。
- **风格约束**（CI flake8）：行宽 ≤ 127，复杂度 ≤ 10；`E9/F63/F7/F82` 为硬性错误。
- **导出**：新增公共 API 时同步更新 `yukkurimandarin/__init__.py` 的 `__all__`。
- **编码**：所有文件 UTF-8，无 BOM。

## 7. 测试规范

- 框架：pytest；配置在 `pyproject.toml` 的 `[tool.pytest.ini_options]`（`pythonpath = "."`、`testpaths = "tests"`）。
- 当前基线：`uv run pytest` 全部通过；`uv run flake8 . --max-complexity=10 --max-line-length=127` → 0。
- 命名：`tests/test_<模块名>.py`，与源码模块对应；大量使用 `@pytest.mark.parametrize` 做表驱动测试。
- 文件系统：使用 `tmp_path`，不要写仓库内文件；不要引入 session 级 fixture。
- 内置库：测试默认转换会读内置库；不要尝试写它。需要可写库时用 `PinyinRepository.create(tmp_path / "x.db", ...)`。
- 数据解耦：端到端固定用例使用 `tests/conftest.py` 的 `mock_config`（固定测试音节表），
  记号层用例使用 `tests/test_render.py` 里的 `_TEST_READINGS`；只有数据不变量测试
  （表完整性、短读必须一拍、遍历 `READINGS` 的 round-trip）直接读 `READINGS` / `SHORT`。
  调整 `readings.py` 或内置库时，不应需要修改这些固定端到端用例。
- 可选依赖：用 `pytest.importorskip("jieba")` / `pytest.importorskip("openpyxl")`，不要用模块级 `_HAS_*` 标志。
- `tests/test.py`、`tests/modify_pydb.py` 是手动脚本，不会被 pytest 收集。
- 修改数字读法、变调或数据库行为时，务必补对应的参数化用例。

## 8. 发版与 CI/CD

- **CI**（`CI.yml`）：PR 到 `main` 时触发（`docs/**`、`README.md` 变更不触发）；矩阵 3 OS × Python 3.9–3.14；`uv sync --frozen --all-extras` 后跑 flake8、文档链接检查、Pyright 与 pytest。
- **CD**（`CD.yml`）：PR 合并到 `main` 时触发；`uv build` 后发布 PyPI（可信发布，`skip-existing: true`），并创建 GitHub Release。

### 8.1 分支命名（重要）

CD 会把 **PR 的 head 分支名原样**当作 release 标题和 tag：`tag_name = v<分支名>`。因此：

- **准备合并到 `main` 的分支，分支名必须就是版本号**，例如 `2.0.0`、`2.0.1`；不要加 `dev/`、`feat/`、`fix/` 等前缀，不要包含 `/`，也不要带 `v` 前缀（tag 会自动加 `v`，否则会变成 `vv2.0.0`）。
- 反例：`dev/2.0.0-alpha` 会生成 release 标题 `dev/2.0.0-alpha` 和 tag `vdev/2.0.0-alpha`。
- 分支名必须与 `pyproject.toml` 的 `version`、`docs/CHANGELOG.md` 顶部条目的版本一致。
- 纯文档分支（只改 `docs/**` / `README.md`）不会触发 CD，可以用描述性名字；但一旦包含代码改动并准备合并到 `main`，就应改成版本号。
- 已经用错名字时，合并前用 `git branch -m 2.0.0` 重命名；如果远程已有旧分支，再按需推送新分支、删除旧分支。

**Agent 行为要求**：在新建分支（`git switch -c` / `git checkout -b`）之前，必须提醒用户：

> CD 会把分支名直接当作版本号和 tag；请确认分支名是不带前缀、不带 `/` 的版本号（例如 `2.0.0`），否则 release 标题和 tag 会出错。

如果用户给出的分支名不是合法版本号（例如 `dev/...`、`feat/...`、`fix/...`），不要直接创建；先指出风险，请用户确认或改名。临时分支也应在开 PR 前改成版本号。

### 8.2 发版清单

1. 新建分支，分支名 = 新版本号（见 8.1）；
2. 更新 `pyproject.toml` 的 `version`；
3. 在 `docs/CHANGELOG.md` 顶部新增版本条目（日期 + 改动列表），必要时同步 README；
4. 开 PR 到 `main` 并合并 → CD 自动发布。

## 9. 注意事项与陷阱

- **不要直接写内置库**。需要重建时先 `build_database` 到临时路径，再复制替换 `yukkurimandarin/data/yinjie_database.db`；复制后确认 `PRAGMA journal_mode` 为 `delete`、目录下没有 `-wal`/`-shm`。
- 修改发音规则时，记号合成在 `phonology/notation.py`，默认音节表在 `tablegen/readings.py`；重建数据库用 `tools/build_db.py`，不要手改 SQLite 行。
- `apply()` 只能对原始拼音调用一次；不要把变调后的 Document 再传进去。
- `without_accent` 直接跳过记号步骤，不要拿它清洗用户原文；`keep` 模式保留的原文不受影响。
- 数字读法按“亿 / 万 / 个”分级；改 `normalize.py` 时跑 `test_normalize.py` 的全部分级用例。
- 不要提交 `*.csv`、`*.xlsx`、`*.old`、`*.db-wal`、`*.db-shm`，以及根目录导出的 `/yinjie_database.db`（已在 `.gitignore`）。
- Windows 控制台中文/假名乱码是代码页（GBK）问题，文件本身是 UTF-8，不要“修复”文件编码。
- `yukkurimandarin1-bak/`、`yukkurimandarin2-bak/` 是历史备份，已被 git 忽略，也被 `.flake8` 排除；不要从里面 import。
- 1.0 的 `core.divide/combine`、`/0` 哨兵、`DatabaseManager` 都已删除；迁移旧代码时改用 `Document`、`PinyinRepository`。

## 10. 已知限制

- 连续上声使用机械 2+1 分组：`我很好` 会得到 `2+2+3`，而非正确的 `1+2`。
- `一楼` 这类序数/数量歧义无法只靠字面判断，默认按数量词读去声。
- `V-一-V` 用数词/量词表做启发式排除；名词重叠等边缘情况仍可能误判。
- `动词 + 一 + 量词`（看一眼、等一下）未读轻声，只处理了 `V-一-V`。
- jieba 只参与多音字消歧，不参与上声变调分组。
- 汉字识别范围是基本区 `U+4E00–U+9FFF`，扩展 A 区暂不识别。
- H/L 只有两档，上声 214 的尾升、儿化等暂未建模。
- 数据库里的声/韵/短读只支持平假名；AquesTalk 的音声记号不接受片假名。
- pypinyin 的轻声词库覆盖不全（有的词无词组条目，有的条目标全调）。`pipeline/neutral.py`
  的 `NEUTRAL_WORDS` 以必读表 548 条版中的 256 条可判定词做覆盖，`FULL_TONE_ZI_WORDS`
  纠正常见实义“子”；未收录的词、以及默认按全调处理的语境依赖词（东西/地方/故事/精神等）
  仍可能读全调。
- `base_tone` 记录的是 pypinyin 给出的声调（「一」「不」已带变调），不是严格的词本调；当前只用于轻声定性（只看 3 声）。
