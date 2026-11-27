# POForge

> 零依赖 · 离线优先 · 确定性的 GNU gettext 翻译目录工具箱

[English](README_en.md) · [繁體中文](README_zh-TW.md)

---

## 🎉 介绍

**POForge** 是一个纯 Python 标准库实现的 GNU gettext 工具箱，专注于 `.po` / `.pot` / `.mo` 文件的解析、校验、统计、合并与编译。它诞生于一个真实痛点：翻译文件往往散落在 CI 流水线的角落里，缺少一个**无需安装任何依赖、可在离线环境运行、输出稳定可复现**的质量把关工具。

与同类库相比，POForge 的定位是「**翻译质量的可执行守卫**」——不只是读写文件，更能主动发现占位符错配、fuzzy 残留、未翻译条目等会导致线上事故的问题，并以 CI 友好的方式（退出码 + SARIF 报告）融入你的构建流程。

- 🧩 **零依赖**：仅用 Python 标准库，拷贝即用，无网络、无 pip 安装。
- 🔒 **离线优先**：所有操作在本地完成，不上传任何翻译内容。
- 🎯 **确定性**：同一输入永远产出逐字节一致的结果，可安全纳入版本控制。

## ✨ 特性

- 📖 **完整解析**：多行字符串、转义序列、上下文（`msgctxt`）、复数形式、`#~` 废弃条目与 header 元数据一网打尽。
- 🧪 **质量审计**：检测占位符缺失/多余、`fuzzy` 残留、重复 `msgid`、复数形式缺失等 8 类问题。
- 📊 **覆盖率统计**：精确计算翻译率，区分未翻译与 fuzzy，标注语言。
- 🔀 **智能合并**：以 POT 为模板更新 PO，保留已有译文，自动废弃移除的条目。
- ⚙️ **MO 编译/反编译**：纯 `struct` 实现 GNU MO 二进制格式，支持小端/大端与复数。
- 🤖 **CI 原生**：`--fail-on-error` 网关 + SARIF 2.1.0 报告，无缝对接代码扫描面板。
- 🌐 **三语文档**：简中 / 繁中 / English 母语级表达。

## 🚀 快速开始

**环境要求**：Python 3.8+（无需安装任何第三方包）

```bash
# 克隆仓库（或直接下载 pforge/ 目录）
git clone https://github.com/gitstq/POForge.git
cd POForge

# 查看版本
python3.11 -m pforge version

# 审计翻译质量
python3.11 -m pforge audit locale/zh_CN/LC_MESSAGES/messages.po

# 查看覆盖率
python3.11 -m pforge coverage locale/zh_CN/LC_MESSAGES/messages.po
```

无需安装：所有命令均可通过 `python3.11 -m pforge` 直接运行。

## 📖 使用指南

### 命令行

```bash
# 解析为 JSON 清单
python3.11 -m pforge parse messages.po -o manifest.json

# 审计并输出 SARIF（CI 用）
python3.11 -m pforge audit messages.po -f sarif -o report.sarif

# CI 网关：发现 error 级问题时退出码为 1
python3.11 -m pforge audit messages.po --fail-on-error

# 编译为 MO 二进制
python3.11 -m pforge compile messages.po -o messages.mo

# 从 MO 反编译回 PO
python3.11 -m pforge decompile messages.mo -o restored.po

# 用 POT 模板更新 PO
python3.11 -m pforge merge messages.pot messages.po -o updated.po

# 规范化格式
python3.11 -m pforge format messages.po -o formatted.po --width 78
```

### Python 库

```python
from pforge import parse, audit, coverage, compile_mo

# 解析
with open("messages.po", encoding="utf-8") as f:
    catalog = parse(f.read())

# 覆盖率
cov = coverage(catalog)
print(f"翻译覆盖率: {cov.percent:.2f}%")

# 审计
report = audit(catalog)
for issue in report.issues:
    print(f"[{issue.severity}] {issue.code}: {issue.message}")

# 编译 MO
with open("messages.mo", "wb") as f:
    f.write(compile_mo(catalog))
```

### 审计规则一览

| 代码 | 级别 | 含义 |
|------|------|------|
| `E_DUPLICATE` | error | 重复的 `msgid` |
| `E_UNTRANSLATED` | error | 译文为空或缺失 |
| `E_PLURAL` | error | 复数形式不足 |
| `E_PLACEHOLDER_MISSING` | error | 译文缺少占位符 |
| `W_PLACEHOLDER_EXTRA` | warning | 译文多出占位符 |
| `W_FUZZY` | warning | fuzzy 标记未清除 |

## 💡 设计迭代

本项目严格参考社区经典库 `polib` 的**产品逻辑**（支持 PO/POT/MO），但代码完全自研，并做了以下差异化优化：

1. **性能**：单次线性扫描解析，避免重复遍历；占位符审计使用多重集合比对，复杂度 O(n)。
2. **功能**：新增占位符一致性审计、SARIF 输出、CI 退出码网关、确定性序列化——这些是纯读写库所不具备的。
3. **兼容**：支持 Python 3.8+，覆盖小端/大端 MO、复数、上下文、废弃条目等边缘场景。
4. **易用**：库与 CLI 双形态，`python -m pforge` 免安装即可运行。
5. **质量**：修复了同类工具常见的「注释行被误判为独立条目」「MO 复数反序列化丢失」等问题，28 个单元测试全量覆盖。

> 自测标准：28 项单元测试全部通过，涵盖解析边界、序列化往返、MO 往返、审计规则、覆盖率、合并及所有 CLI 子命令。

## 📦 打包部署

POForge 是**库类项目**，无需 Release，可直接作为 Python 包集成：

```bash
# 运行测试
python3.11 -m unittest discover -s tests -v

# 本地安装（可选）
pip install .

# 构建分发包
python3.11 -m pip install build
python3.11 -m build
```

**集成示例**：将 `pforge/` 目录拷入你的项目，或 `pip install git+https://github.com/gitstq/POForge.git`，然后在 CI 中加入：

```yaml
- name: Audit translations
  run: python -m pforge audit locale/zh_CN/LC_MESSAGES/messages.po --fail-on-error
```

## 🤝 贡献

欢迎贡献！请先阅读 [CONTRIBUTING.md](CONTRIBUTING.md)。我们遵循 Angular 提交规范（`feat` / `fix` / `docs` / `refactor` / `test`），并要求所有改动附带单元测试。请确保：零依赖、确定性输出、三语文档同步更新。

## 📄 协议

本项目采用 [MIT License](LICENSE) 开源。Copyright © 2026 gitstq.
