# 🍊Yukkuri-Mandarin：油库里普通话

[![PyPI - Version](https://img.shields.io/pypi/v/yukkuri-mandarin.svg)](https://pypi.org/project/yukkuri-mandarin)
[![Python Version](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Checked with pyright](https://microsoft.github.io/pyright/img/pyright_badge.svg)](https://microsoft.github.io/pyright/)
![OS Independent](https://img.shields.io/badge/OS-independent-green.svg)

<img width="1280" height="640" alt="欢迎来到油库里普通话！" src="https://github.com/wubzbz/Yukkuri-Mandarin/blob/main/docs/Asset/cover/YM-new-current.png" />

---

[**简**](https://github.com/wubzbz/Yukkuri-Mandarin/blob/main/README.md) | [繁](https://github.com/wubzbz/Yukkuri-Mandarin/blob/main/README.zh-TW.md)

[油库里普通话](https://pypi.org/project/yukkuri-mandarin/)（Yukkuri-Mandarin）是一个尝试使用日语的假名（五十音）系统来模拟拼读现代汉语普通话的Python包。

“伪中国语”（偽中国語 / ぎちゅうごくご）是一种基于日语逻辑，但不使用日语中的假名，仅通过汉字来构建句子的语言游戏形式。反过来，仅使用日语假名来拼读普通话发音形成的“句子”或可称之为“伪日本语”。例如“油库里普通话”，使用平假名模拟其**音节**将是“よう　くう　りい　ぷう　とん　ふあ”。同时，基于日语高低音模式模拟普通话**声调**，得到类似“ <ins>よ</ins>/̅う̅く̅\\<ins>うりいぷう</ins>/̅と̅ん̅ふ̅\\<ins>あ</ins>”的结果。

目前，现有的普通话->假名转换工具大部分仅能实现[音节](https://github.com/wubzbz/Yukkuri-Mandarin/blob/main/docs/phonology.md#1-基本概念)的模拟，而不能还原[声调](https://github.com/wubzbz/Yukkuri-Mandarin/blob/main/docs/phonology.md#1-基本概念)。如果直接利用其输出的结果生成[油库里语音](https://github.com/wubzbz/Yukkuri-Mandarin/blob/main/docs/phonology.md#2-什么是油库里语音)将得到类似“棒读”的机械发音。本项目在实现这些功能的基础上，借助语音合成软件的“[音声记号](https://github.com/wubzbz/Yukkuri-Mandarin/blob/main/docs/phonology.md#3-什么是音声记号)”，在输出结果中标记高低音形成声调拟音，使发音更加接近普通话。

您可以将转换结果用于[AquesTalkPlayer](https://www.a-quest.com/products/aquestalkplayer.html)、[油库里MovieMaker](https://manjubox.net/ymm4/)和其他支持音声记号的语音合成工具，以实现中文油库里语音的合成。此外，本项目还提供了拼音数据库管理功能，如果您对某个字的发音不满意，或者某些生僻字缺少发音，您可以方便地自定义发音数据。祝您玩得愉快~

> 让我们说中文！

> [!TIP]
> 👉了解[Re-Hatsuon Tool](https://github.com/wubzbz/ReHatsuonTool)，一款使用油库里普通话（本项目）向[油库里MovieMaker4](https://manjubox.net/ymm4/)工程项目添加普通话语音物件的软件！<br>
> ![demo](./docs/Asset/re-hatsuon.png)

## 目录

- [安装方法](#安装方法)
- [使用方法](#使用方法)
- [环境与依赖](#环境与依赖)
- [常见问题](#常见问题)
- [更新日志](#更新日志)
- [附注](#附注)


## 安装方法

:star: **（推荐）** 安装所有可选依赖项：

```bash
pip install yukkuri-mandarin[all]
```

不带可选依赖项：

```bash
pip install yukkuri-mandarin
```

使用可选依赖项 `jieba` 进行分词可以提高多音字读音准确性：

```bash
pip install yukkuri-mandarin[jieba]
```

如果要使用导出/导入Excel文档的功能，请安装可选依赖项 `openpyxl` ：

```bash
pip install yukkuri-mandarin[openpyxl]
```

如果要从本地安装/给无法联网的设备安装/从源码编译安装，请看[更多安装方式](https://github.com/wubzbz/Yukkuri-Mandarin/blob/main/docs/installation.md)。


## 使用方法

将中文句子转换为“伪日本语”：

```python
import yukkurimandarin as ym

result = ym.text_convert("油库里普通话。")
print(result)
```

将汉语拼音句子（以**空格**分开音节，各音节末尾添加表示声调的数字）转换为“伪日本语”：

```python
import yukkurimandarin as ym

result = ym.pinyin_convert("you2 ku4 li3 pu3 tong1 hua4 .")
print(result)
```

请查看更详细的[使用方法介绍](https://github.com/wubzbz/Yukkuri-Mandarin/blob/main/docs/usage.md)。


## 环境与依赖

- 支持 **Python 3.9** 及以上。

- 必需依赖：

    - [pypinyin](https://pypi.org/project/pypinyin/) 0.54.0 及以上。

- 可选依赖：

    - [jieba](https://pypi.org/project/jieba/) 0.42.1 及以上。
    
    - [openpyxl](https://pypi.org/project/openpyxl/) 3.1.5 及以上。

谨在此向上述包的开发者们表达感谢！


## 常见问题

#### Q: 我需要有日语基础吗？

A: **不需要。** 但是如果您掌握了假名发音将帮助您调整您不满意的发音数据。

#### Q: 某个音读错了/缺少某个音/我想修改某个音

A: 请使用[拼音数据库管理](https://github.com/wubzbz/Yukkuri-Mandarin/blob/main/docs/database-mngr.md)模块。

#### Q: 发音没有声调，而且断断续续？

A: 请先阅读[使用方法介绍](https://github.com/wubzbz/Yukkuri-Mandarin/blob/main/docs/usage.md)。同时，确认您使用的语音合成软件是否支持[音声记号](https://github.com/wubzbz/Yukkuri-Mandarin/blob/main/docs/phonology.md#3-什么是音声记号)。

#### Q: 为什么无法生成油库里语音？

A: 请首先检查转换后的假名拟音中是否包含非法字符。具体请查看[使用方法介绍](https://github.com/wubzbz/Yukkuri-Mandarin/blob/main/docs/usage.md#五注意事项)。

#### Q: 我遇到了问题/我有一个建议/我需要某个功能

A: 请在[issue](https://github.com/wubzbz/Yukkuri-Mandarin/issues)板块提出，或者给作者发邮件：wubzbz@126.com


## 更新日志

### 3.0.1

- 修复常用轻声词被 pypinyin 漏标的问题（如「爸爸」不再读成「bàbà」）。
- 修正常见实义「子」被误标轻声的问题（如「电子」「孔子」）。
- 语境依赖词（「东西」「地方」等）默认保持全调。
- 句末高音后两拍低音段不再补最后一个 `/`：`H'L/L` 改为 `H'LL`。

### 3.0.0 （重大更新）

> [!WARNING]
> **破坏性更新**：采用了更简洁的数据库结构与更合理的音声记号规则，与旧版本**不兼容**。
> （见[数据库管理](./docs/database-mngr.md)）

- ⚠️ 数据库改为按音节存「声/韵/轻声短读」三部分。声调映射与音声记号由代码按一套固定的
  规则生成，不再通过数据库暴露给用户。
- ⚠️ 旧版数据库 schema（v2 及更早）不再支持。
- 🆕 **优化了轻声读法。** 轻声支持短读，从数据库读取，可像普通音节一样编辑。
- 🆕 **无需您劳神，音声记号自动合成！** 现在以拍为单位自动标示高低音，更精细、更准确、更友好！

查看[更新历史](./docs/CHANGELOG.md)。


## 附注

- 作者在制作题图时使用了人工智能辅助。
- 题图中的人物“雾雨魔理沙”形象的原作者为：©上海アリス幻樂団。
- [`yukkurimandarin`](https://pypi.org/project/yukkuri-mandarin/) is distributed under the terms of the [MIT](https://spdx.org/licenses/MIT.html) license.
