# POForge

> 零依賴 · 離線優先 · 確定性的 GNU gettext 翻譯目錄工具箱

[简体中文](README.md) · [English](README_en.md)

---

## 🎉 介紹

**POForge** 是一個純 Python 標準庫實作的 GNU gettext 工具箱，專注於 `.po` / `.pot` / `.mo` 檔案的解析、驗證、統計、合併與編譯。它誕生於一個真實痛點：翻譯檔案往往散落在 CI 流程的角落，缺少一套**無需安裝任何依賴、可在離線環境執行、輸出穩定可重現**的品質把關工具。

相較於同類函式庫，POForge 的定位是「**翻譯品質的可執行守衛**」——不只讀寫檔案，更能主動發現佔位符錯配、fuzzy 殘留、未翻譯條目等會導致上線事故的問題，並以 CI 友善的方式（退出碼 + SARIF 報告）融入建置流程。

- 🧩 **零依賴**：僅用 Python 標準庫，複製即用，無網路、無 pip 安裝。
- 🔒 **離線優先**：所有操作在本機完成，不上傳任何翻譯內容。
- 🎯 **確定性**：相同輸入永遠產出逐位元組一致的結果，可安全納入版本控制。

## ✨ 特性

- 📖 **完整解析**：多行字串、轉義序列、上下文（`msgctxt`）、複數形式、`#~` 廢棄條目與 header 中繼資料一網打盡。
- 🧪 **品質稽核**：偵測佔位符缺失/多餘、`fuzzy` 殘留、重複 `msgid`、複數形式缺失等 8 類問題。
- 📊 **覆蓋率統計**：精確計算翻譯率，區分未翻譯與 fuzzy，並標註語言。
- 🔀 **智慧合併**：以 POT 為範本更新 PO，保留既有譯文，自動廢棄移除的條目。
- ⚙️ **MO 編譯/反編譯**：純 `struct` 實作 GNU MO 二進位格式，支援小端/大端與複數。
- 🤖 **CI 原生**：`--fail-on-error` 閘道 + SARIF 2.1.0 報告，無縫對接程式碼掃描面板。
- 🌐 **三語文件**：簡中 / 繁中 / English 母語級表達。

## 🚀 快速開始

**環境需求**：Python 3.8+（無需安裝任何第三方套件）

```bash
# 複製專案（或直接下載 pforge/ 目錄）
git clone https://github.com/gitstq/POForge.git
cd POForge

# 查看版本
python3.11 -m pforge version

# 稽核翻譯品質
python3.11 -m pforge audit locale/zh_CN/LC_MESSAGES/messages.po

# 查看覆蓋率
python3.11 -m pforge coverage locale/zh_CN/LC_MESSAGES/messages.po
```

無需安裝：所有指令均可透過 `python3.11 -m pforge` 直接執行。

## 📖 使用指南

### 命令列

```bash
# 解析為 JSON 清單
python3.11 -m pforge parse messages.po -o manifest.json

# 稽核並輸出 SARIF（CI 用）
python3.11 -m pforge audit messages.po -f sarif -o report.sarif

# CI 閘道：發現 error 級問題時退出碼為 1
python3.11 -m pforge audit messages.po --fail-on-error

# 編譯為 MO 二進位
python3.11 -m pforge compile messages.po -o messages.mo

# 從 MO 反編譯回 PO
python3.11 -m pforge decompile messages.mo -o restored.po

# 用 POT 範本更新 PO
python3.11 -m pforge merge messages.pot messages.po -o updated.po

# 正規化格式
python3.11 -m pforge format messages.po -o formatted.po --width 78
```

### Python 函式庫

```python
from pforge import parse, audit, coverage, compile_mo

with open("messages.po", encoding="utf-8") as f:
    catalog = parse(f.read())

cov = coverage(catalog)
print(f"翻譯覆蓋率: {cov.percent:.2f}%")

report = audit(catalog)
for issue in report.issues:
    print(f"[{issue.severity}] {issue.code}: {issue.message}")

with open("messages.mo", "wb") as f:
    f.write(compile_mo(catalog))
```

### 稽核規則一覽

| 代碼 | 級別 | 含義 |
|------|------|------|
| `E_DUPLICATE` | error | 重複的 `msgid` |
| `E_UNTRANSLATED` | error | 譯文為空或缺失 |
| `E_PLURAL` | error | 複數形式不足 |
| `E_PLACEHOLDER_MISSING` | error | 譯文缺少佔位符 |
| `W_PLACEHOLDER_EXTRA` | warning | 譯文多出佔位符 |
| `W_FUZZY` | warning | fuzzy 標記未清除 |

## 💡 設計迭代

本專案嚴格參考社群經典函式庫 `polib` 的**產品邏輯**（支援 PO/POT/MO），但程式碼完全自研，並做以下差異化優化：

1. **效能**：單次線性掃描解析，避免重複走訪；佔位符稽核使用多重集合比對，複雜度 O(n)。
2. **功能**：新增佔位符一致性稽核、SARIF 輸出、CI 退出碼閘道、確定性序列化——這些是純讀寫函式庫所不具備的。
3. **相容**：支援 Python 3.8+，涵蓋小端/大端 MO、複數、上下文、廢棄條目等邊緣情境。
4. **易用**：函式庫與 CLI 雙形態，`python -m pforge` 免安裝即可執行。
5. **品質**：修復同類工具常見的「註解行被誤判為獨立條目」「MO 複數反序列化丟失」等問題，28 個單元測試全量覆蓋。

> 自測標準：28 項單元測試全部通過，涵蓋解析邊界、序列化往返、MO 往返、稽核規則、覆蓋率、合併及所有 CLI 子命令。

## 📦 打包部署

POForge 是**函式庫專案**，無需 Release，可直接作為 Python 套件整合：

```bash
# 執行測試
python3.11 -m unittest discover -s tests -v

# 本機安裝（選用）
pip install .

# 建置發行包
python3.11 -m pip install build
python3.11 -m build
```

**整合範例**：將 `pforge/` 目錄複製進專案，或 `pip install git+https://github.com/gitstq/POForge.git`，然後在 CI 加入：

```yaml
- name: Audit translations
  run: python -m pforge audit locale/zh_CN/LC_MESSAGES/messages.po --fail-on-error
```

## 🤝 貢獻

歡迎貢獻！請先閱讀 [CONTRIBUTING.md](CONTRIBUTING.md)。我們遵循 Angular 提交規範（`feat` / `fix` / `docs` / `refactor` / `test`），並要求所有變更附帶單元測試。請確保：零依賴、確定性輸出、三語文件同步更新。

## 📄 協議

本專案採用 [MIT License](LICENSE) 開源。Copyright © 2026 gitstq.
