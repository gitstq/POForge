# POForge 设计文档

## 1. 定位与目标

POForge 是一个零依赖、离线优先、确定性的 GNU gettext 工具箱。目标是提供从解析、校验、统计到编译的完整闭环，并作为「翻译质量的可执行守卫」融入 CI。

## 2. 技术栈

- 语言：Python 3.8+（仅标准库）
- 核心模块：`dataclasses`（模型）、`re`（占位符）、`struct`（MO 二进制）、`argparse`（CLI）、`json`（报告）、`unittest`（测试）

## 3. 架构

```
pforge/
├── model.py      # Entry / Catalog 数据模型
├── parser.py     # PO/POT 解析器（含转义、复数、上下文、废弃条目）
├── writer.py     # 确定性序列化器
├── mo.py         # MO 编译/反编译（struct，大小端）
├── audit.py      # 质量审计引擎（8 类规则）
├── coverage.py   # 覆盖率统计
├── merge.py      # POT -> PO 合并更新
├── report.py     # text/json/sarif 报告渲染
├── cli.py        # argparse CLI（8 个子命令）
└── __init__.py   # 公共 API
```

数据流：`PO 文本 → parser → Catalog → {audit / coverage / merge / compile_mo} → 报告 / MO / PO`

## 4. 功能清单

| 模块 | 功能 |
|------|------|
| parse | 完整 PO 语法；转义；header 元数据 |
| serialize | 确定性输出；可控折行 |
| audit | 占位符一致性、fuzzy、未翻译、重复、复数缺失 |
| coverage | 覆盖率、语言标注 |
| merge | 模板更新、保留译文、废弃移除项 |
| compile/decompile | GNU MO 二进制、大小端、复数 |
| CLI | parse/audit/coverage/compile/decompile/merge/format/version |

## 5. 差异化

参考 `polib` 产品逻辑，但代码自研；新增审计/SARIF/CI 网关/确定性序列化；修复注释误判与复数丢失等缺陷。

## 6. 自测标准

28 项单元测试，覆盖解析边界、往返一致性、审计规则、覆盖率、合并、所有 CLI 子命令与 `python -m` 入口。全部通过方可发布。
