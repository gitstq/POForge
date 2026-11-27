"""翻译覆盖率统计模块。

提供整体覆盖率、按语言（header Language）标注，
以及确定性排序的统计结果。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

from .model import Catalog


@dataclass
class Coverage:
    """覆盖率统计结果。"""

    total: int
    translated: int
    untranslated: int
    fuzzy: int
    obsolete: int
    header: int
    percent: float
    language: str = ""

    def as_dict(self) -> Dict[str, object]:
        return {
            "language": self.language,
            "total": self.total,
            "translated": self.translated,
            "untranslated": self.untranslated,
            "fuzzy": self.fuzzy,
            "obsolete": self.obsolete,
            "header": self.header,
            "percent": round(self.percent, 2),
        }


def coverage(catalog: Catalog) -> Coverage:
    """计算目录的翻译覆盖率。

    统计口径：translatable 条目（排除 header 与 obsolete）中，
    translated 属性为 True 的比例。fuzzy 条目计入未翻译。
    """
    trans = catalog.translatable
    total = len(trans)
    translated = sum(1 for e in trans if e.translated)
    fuzzy = sum(1 for e in trans if e.fuzzy)
    obsolete = sum(1 for e in catalog.entries if e.obsolete)
    header = sum(1 for e in catalog.entries if e.is_header)
    untranslated = total - translated
    percent = (translated / total * 100) if total else 100.0
    language = catalog.metadata.get("Language", "")
    return Coverage(
        total=total, translated=translated, untranslated=untranslated,
        fuzzy=fuzzy, obsolete=obsolete, header=header, percent=percent,
        language=language,
    )
