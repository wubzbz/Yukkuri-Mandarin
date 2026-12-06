# 🍊Yukkuri-Mandarin：油庫裡普通話

[![PyPI - Version](https://img.shields.io/pypi/v/yukkuri-mandarin.svg)](https://pypi.org/project/yukkuri-mandarin)
[![Python Version](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Checked with pyright](https://microsoft.github.io/pyright/img/pyright_badge.svg)](https://microsoft.github.io/pyright/)
![OS Independent](https://img.shields.io/badge/OS-independent-green.svg)

<img width="1280" height="640" alt="歡迎來到油庫裡普通話！" src="https://github.com/user-attachments/assets/836f84ec-d0ba-4373-93e1-1318e44273dd" />

---

[简](README.md) | **繁**

[油庫裡普通話](https://pypi.org/project/yukkuri-mandarin/)（Yukkuri-Mandarin）是一個嘗試使用日語的假名（五十音）系統來模擬拼讀現代漢語普通話的 Python 套件。

「偽中國語」（偽中国語 / ぎちゅうごくご）是一種基於日語邏輯，但不使用日語中的假名，僅透過漢字來構建句子的語言遊戲形式。反過來，僅使用日語假名來拼讀普通話發音形成的「句子」或可稱之為「偽日本語」。例如「油庫裡普通話」，使用平假名模擬其**音節**將是「よう　くう　りい　ぷう　とん　ふあ」。同時，基於日語高低音模式模擬普通話**聲調**，得到類似「 <ins>よ</ins>/̅う̅く̅\\<ins>うりいぷう</ins>/̅と̅ん̅ふ̅\\<ins>あ</ins>」的結果。

目前，現有的普通話→假名轉換工具大部分僅能實現[音節](https://github.com/wubzbz/Yukkuri-Mandarin/blob/main/docs/phonology.md#1-基本概念)的模擬，而不能還原[聲調](https://github.com/wubzbz/Yukkuri-Mandarin/blob/main/docs/phonology.md#1-基本概念)。如果直接利用其輸出的結果生成[油庫裡語音](https://github.com/wubzbz/Yukkuri-Mandarin/blob/main/docs/phonology.md#2-什么是油库里语音)將得到類似「棒讀」的機械發音。本專案在實現這些功能的基礎上，藉助語音合成軟體的「[音聲記號](https://github.com/wubzbz/Yukkuri-Mandarin/blob/main/docs/phonology.md#3-什么是音声记号)」，在輸出結果中標記高低音形成聲調擬音，使發音更加接近普通話。

您可以將轉換結果用於[AquesTalkPlayer](https://www.a-quest.com/products/aquestalkplayer.html)、[油庫裡MovieMaker](https://manjubox.net/ymm4/)和其他支援音聲記號的語音合成工具，以實現中文油庫裡語音的合成。此外，本專案還提供了拼音資料庫管理功能，如果您對某個字的發音不滿意，或者某些生僻字缺少發音，您可以方便地自訂發音資料。祝您玩得愉快~

> 讓我們說中文！

> [!TIP]
> 👉瞭解[Re-Hatsuon Tool](https://github.com/wubzbz/ReHatsuonTool)，一款使用油庫裡普通話（本專案）向[YukkuriMovieMaker4](https://manjubox.net/ymm4/)工程專案新增普通話語音物件的軟體！<br>
> ![demo](./docs/Asset/re-hatsuon.png)

## 目錄

- [安裝方法](#安裝方法)
- [使用方法](#使用方法)
- [環境與相依](#環境與相依)
- [常見問題](#常見問題)
- [更新日誌](#更新日誌)
- [附註](#附註)


## 安裝方法

:star: **（推薦）** 安裝所有可選相依套件：

```bash
pip install yukkuri-mandarin[all]
```

不含可選相依套件：

```bash
pip install yukkuri-mandarin
```

使用可選相依套件 `jieba` 進行斷詞可以提高多音字讀音準確性：

```bash
pip install yukkuri-mandarin[jieba]
```

如果要使用匯出/匯入 Excel 檔案的功能，請安裝可選相依套件 `openpyxl`：

```bash
pip install yukkuri-mandarin[openpyxl]
```

如果要從本機安裝/給無法連網的裝置安裝/從原始碼編譯安裝，請看[更多安裝方式](https://github.com/wubzbz/Yukkuri-Mandarin/blob/main/docs/installation.md)。


## 使用方法

將中文句子轉換為「偽日本語」：

```python
import yukkurimandarin as ym

result = ym.text_convert("油庫裡普通話。")
print(result)
```

將漢語拼音句子（以**空格**分開音節，各音節末尾新增表示聲調的數字）轉換為「偽日本語」：

```python
import yukkurimandarin as ym

result = ym.pinyin_convert("you2 ku4 li3 pu3 tong1 hua4 .")
print(result)
```

請檢視更詳細的[使用方法介紹](https://github.com/wubzbz/Yukkuri-Mandarin/blob/main/docs/usage.md)。


## 環境與相依

- 支援 **Python 3.9** 及以上。

- 必需相依：

    - [pypinyin](https://pypi.org/project/pypinyin/) 0.54.0 及以上。

- 可選相依：

    - [jieba](https://pypi.org/project/jieba/) 0.42.1 及以上。
    
    - [openpyxl](https://pypi.org/project/openpyxl/) 3.1.5 及以上。

謹在此向上述套件的開發者們表達感謝！


## 常見問題

#### Q: 我需要有日語基礎嗎？

A: **不需要。** 但是如果您掌握了假名發音，將幫助您調整您不滿意的發音資料。

#### Q: 某個音讀錯了/缺少某個音/我想修改某個音

A: 請使用[拼音資料庫管理](https://github.com/wubzbz/Yukkuri-Mandarin/blob/main/docs/database-mngr.md)模組。

#### Q: 發音沒有聲調，而且斷斷續續？

A: 請先閱讀[使用方法介紹](https://github.com/wubzbz/Yukkuri-Mandarin/blob/main/docs/usage.md)。同時，確認您使用的語音合成軟體是否支援[音聲記號](https://github.com/wubzbz/Yukkuri-Mandarin/blob/main/docs/phonology.md#3-什么是音声记号)。

#### Q: 為什麼無法生成油庫裡語音？

A: 請首先檢查轉換後的假名擬音中是否包含非法字元。具體請查看[使用方法介紹](https://github.com/wubzbz/Yukkuri-Mandarin/blob/main/docs/usage.md#五注意事项)。

#### Q: 我遇到了問題/我有一個建議/我需要某個功能

A: 請在[issue](https://github.com/wubzbz/Yukkuri-Mandarin/issues)區塊提出，或者寄電子郵件給作者：wubzbz@126.com


## 更新日誌

### 3.0.1

- 修正常用輕聲詞被 pypinyin 漏標的問題（如「爸爸」不再讀成「bàbà」）。
- 修正常見實義「子」被誤標輕聲的問題（如「電子」「孔子」）。
- 語境依賴詞（「東西」「地方」等）預設保持全調。
- 句末高音後兩拍低音段不再補最後一個 `/`：`H'L/L` 改為 `H'LL`。

### 3.0.0 （重大更新）

> [!WARNING]
> **破壞性更新**：採用了更簡潔的資料庫結構與更合理的音聲記號規則，與舊版本**不相容**。
> （見[資料庫管理](./docs/database-mngr.md)）

- ⚠️ 資料庫改為按音節存「聲/韻/輕聲短讀」三部分。聲調對應與音聲記號由程式碼按一套固定的
  規則生成，不再透過資料庫暴露給使用者。
- ⚠️ 舊版資料庫 schema（v2 及更早）不再支援。
- 🆕 **優化了輕聲讀法。** 輕聲支援短讀，從資料庫讀取，可像普通音節一樣編輯。
- 🆕 **無需您勞神，音聲記號自動合成！** 現在以拍為單位自動標示高低音，更精細、更準確、更友善！

檢視[更新歷史](./docs/CHANGELOG.md)。


## 附註

- 作者在製作題圖時使用了人工智慧輔助。
- 題圖中的人物「霧雨魔理沙」形象的原作者為：©上海アリス幻樂団。
- [`yukkurimandarin`](https://pypi.org/project/yukkuri-mandarin/) is distributed under the terms of the [MIT](https://spdx.org/licenses/MIT.html) license.
