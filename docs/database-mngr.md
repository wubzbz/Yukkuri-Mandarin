# 如何管理拼音数据库

> [!NOTE]
> 本文档适用于 **3.0** 版以上。参见 [旧版文档导航](archive/README.md)。

## 0. 开始之前

本包内置了一个默认数据库，它是基于一定的[规则](https://github.com/wubzbz/Yukkuri-Mandarin/blob/main/docs/phonology.md)和作者的喜好制定的。**内置库只能读取，不能修改。**（允许用户直接修改包的内容通常不是一个好做法）

如果您发现内置库有数据**错误**，请提交 Issue。如果您只是对某些发音不满意，可以建立属于自己的自定义数据库。随我来看看如何操作吧！

## 1. 一行数据长什么样

| 字段 | 含义 | 例子 |
|---|---|---|
| 音节 | 这个字的音节，不带声调 | `zi`（子） |
| 声 | 声部的假名 | `ず` |
| 韵 | 韵部的假名 | `い` |
| 短读 | 轻声时可以压成一拍时的读法；留空表示没有短读形 | `ず` |

[声部和韵部](https://github.com/wubzbz/Yukkuri-Mandarin/blob/main/docs/phonology.md#41-普通话四声)各自可以有多拍（拗音算一拍；长音的每个假名、拨音各算一拍），拼起来就是这个音节的读法。例如：

| 音节 | 声 | 韵 | 读法 |
|---|---|---|---|
| `zi` | `` | `` | ずい |
| `shang` | `さ` | `あん` | さあん |
| `liang` | `りあ` | `ん` | りあん |

[短读](https://github.com/wubzbz/Yukkuri-Mandarin/blob/main/docs/phonology.md#43-普通话轻声)只在轻声时使用，**必须是一拍**。如果某个音节没提供短读法，它的轻声就正常读「声 + 韵」。例如：

| 音节 | 声 | 韵 | 短读 | 正常读法 | 轻声读法 |
|---|---|---|---|---|---|
| `zi` | `ず` | `い` | `ず` | ずい | ず（如“桌子”） |
| `men` | `め` | `ん` | （空） | めん | めん（没有短读形） |

声部、韵部和短读都请使用**平假名**。AquesTalk 的音声记号不接受片假名。

## 2. 改一个字的发音

假设我们需要修改“上”字的发音shang。

### 第一步：复制内置库

```python
import shutil
from pathlib import Path
import yukkurimandarin

source = Path(yukkurimandarin.__file__).parent / "data" / "yinjie_database.db"
shutil.copy(source, "my_database.db")
print("已复制到 my_database.db")
```

### 第二步：确认原来的值

```python
from yukkurimandarin import PinyinRepository

with PinyinRepository.open("my_database.db") as repo:
    print(repo.get("shang"))
```

应该看到类似：

```text
PinyinEntry(yinjie='shang', onset='さ', rhyme='あん', short='')
```

说明现在“上”字读作`さあん`。

### 第三步：修改声/韵

```python
from yukkurimandarin import PinyinEntry, PinyinRepository

with PinyinRepository.open("my_database.db") as repo:
    repo.upsert(PinyinEntry("shang", "しゃ", "ん"))
```

这样，我们就把“上”的读法改成了`しゃん`。

> [!TIP]
> `upsert` 的意思是“这个音节如果有记录就改，没有就加”。

要改轻声短读，传入第四个参数即可。例如，我们想把“什么”的“么”的轻声改成`も`，只需这样：

```python
with PinyinRepository.open("my_database.db") as repo:
    repo.upsert(PinyinEntry("me", "め", "え", "も"))
```

### 第四步：使用新数据库

```python
from yukkurimandarin import Config, text_convert

config = Config(database="my_database.db")
print(text_convert("上海", config=config))
```

默认库里“上海”本来是 `さ'あ/ん/は/い`，改完以后变成了：

```text
しゃ'ん/は/い
```

大功告成！

> [!TIP]
> 如果改了以后没生效，很可能是因为忘了传 `config=Config(database=新数据库)`，导致还是用的老数据。

## 3. 批量修改（用表格）

只改一两个字时，用上一节的方法最省事。但假如要改很多字，可以把整份数据导出成表格，用 Excel 或文本编辑器改完再导回去。

### 导出

```python
from yukkurimandarin import PinyinRepository
from yukkurimandarin.db import write_table

with PinyinRepository.open() as repo:   # 不传路径 = 内置库，只读
    write_table(repo.iter_all(), "all.csv")
```

这会生成一个 `all.csv`，里面是内置库的全部数据。

> [!NOTE]
> 假如您安装了可选依赖 `openpyxl`，您可以导出为 `.xlsx` 文档，然后在 Excel 中处理。

### 修改

用表格软件打开 `all.csv`，只改您想改的那几行，保存时保持表头不变。

表头必须是：

```text
音节,声,韵,短读
```

### 用改好的表格新建数据库

```python
from yukkurimandarin import PinyinRepository
from yukkurimandarin.db import read_table

entries = read_table("all.csv")
PinyinRepository.create("my_database.db", entries, overwrite=True)
```

`overwrite=True` 表示如果 `my_database.db` 已存在就覆盖它。如果担心误修改已存在的文件，请将其设置为 `False`。

> [!NOTE]
> 假如您安装了可选依赖 `openpyxl`，您可以从 `.xlsx` 文档中读取数据。

### 只合并改动的几行

如果您不想每次导整张表，也可以只准备改动过的行：

```python
from yukkurimandarin import PinyinRepository
from yukkurimandarin.db import read_table

with PinyinRepository.open("my_database.db") as repo:
    repo.upsert_many(read_table("my_changes.csv"))
```

`my_changes.csv` 只需要包含改过的行，表头同样要写全。

> [!NOTE]
> 导入时会逐行检查。CSV 缺列、或前三列中任一列为空，会报错并告诉您行号；xlsx 末尾缺少的空列会被当作空短读。

## 4. 查询和删除

```python
from yukkurimandarin import PinyinRepository

with PinyinRepository.open("my_database.db") as repo:
    entry = repo.get("shang")          # 查一个音节
    deleted = repo.delete("shang")     # 删除一个音节（返回是否删到）
    for item in repo.iter_all():       # 遍历全部
        print(item)
```

3.0 起一个音节只有一行，所以没有“按声调查询/删除”的接口了。

## 5. 常见问题

**改了没生效？**

- 调用 `text_convert` 时忘了传 `config=Config(database="my_database.db")`；
- 文件路径不对，改的是另一份 `.db`；
- 改的是另一个音节（同一个汉字可能有多个读音）。

**改了自定义库以后，好多字查不到？**

如果您是从空库开始的，那库里只有您加的那几行，其他字自然查不到。请用[第2节](#2-改一个字的发音)“复制内置库出来”的方法，或者按[第3节](#3-批量修改用表格)导入完整表格。

**报“只读数据库”/ `ReadOnlyDatabaseError`？**

内置库不能写，请复制一份再改。

**报“旧版拼音数据库（schema v2 及更早）不再支持”？**

3.0 的数据库结构与 2.x 完全不同，且不支持迁移。请从内置库复制，或者用
`python -m yukkurimandarin.tools.build_db my_database.db` 重新生成一份，
再把需要修改的音节补上。

**导入表格报错？**

看报错里的行号，检查那一行：

- 表头是不是 `音节,声,韵,短读`；
- 前三列是不是都有且都不为空；短读可以为空，但必须是一拍；
- 用表格新建数据库时，同一个音节是不是出现了两次（会报“存在重复的音节”）。

**用 xlsx 时提示缺少 `openpyxl`？**

```bash
pip install yukkuri-mandarin[openpyxl]
```

## 6. 进阶用法

- `repo.replace_all(entries)`：用一份完整表格**替换**整个库；只想合并修改时用 `upsert_many`。
- `yukkurimandarin.fill_csv("template.csv")` / `fill_xlsx("template.xlsx")`：导出默认音节表，可用来查看格式或对照。
- `build_database(path)`（`from yukkurimandarin.tools.build_db import build_database`）：按默认音节表重建整个数据库，属于开发/维护工具。
