"""POForge 数据模型。

定义 GNU gettext 目录（catalog）与条目（entry）的纯 Python 表示。
本文件不依赖任何第三方库，所有结构均使用标准库 dataclasses 表达，
以保证零依赖、离线可用与跨版本确定性。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class Entry:
    """单条 gettext 翻译条目。

    属性对应 PO 文件中的语法元素：
    - msgid / msgstr：原文与译文
    - msgctxt：上下文（用于消歧同名原文）
    - msgid_plural / msgstr_plural：复数形式
    - 注释与标志：翻译者注释、提取注释、引用位置、flags（如 fuzzy）
    - obsolete：是否以 ``#~`` 标记废弃
    """

    msgid: str = ""
    msgstr: str = ""
    msgctxt: Optional[str] = None
    msgid_plural: Optional[str] = None
    msgstr_plural: Dict[int, str] = field(default_factory=dict)
    translator_comments: List[str] = field(default_factory=list)
    extracted_comments: List[str] = field(default_factory=list)
    references: List[str] = field(default_factory=list)
    flags: List[str] = field(default_factory=list)
    previous_msgid: Optional[str] = None
    obsolete: bool = False

    @property
    def fuzzy(self) -> bool:
        """是否为 fuzzy（待确认）条目。"""
        return "fuzzy" in self.flags

    @property
    def is_header(self) -> bool:
        """是否为元数据头条目（msgid 为空且非复数）。"""
        return self.msgid == "" and not self.obsolete and self.msgid_plural is None

    @property
    def has_plural(self) -> bool:
        """是否包含复数形式。"""
        return self.msgid_plural is not None

    @property
    def translated(self) -> bool:
        """译文是否填写完成（fuzzy 视为未翻译）。"""
        if self.fuzzy:
            return False
        if self.has_plural:
            return bool(self.msgstr_plural) and all(
                v.strip() for v in self.msgstr_plural.values()
            )
        return bool(self.msgstr.strip())

    @property
    def key(self):
        """条目的唯一键：(上下文, 原文, 复数原文)。"""
        return (self.msgctxt or "", self.msgid, self.msgid_plural or "")


@dataclass
class Catalog:
    """一份完整的 PO/POT 目录。"""

    entries: List[Entry] = field(default_factory=list)
    filename: Optional[str] = None
    metadata: Dict[str, str] = field(default_factory=dict)

    @property
    def header(self) -> Optional[Entry]:
        """返回头条目（若存在）。"""
        for e in self.entries:
            if e.is_header:
                return e
        return None

    @property
    def translatable(self) -> List[Entry]:
        """返回参与翻译统计的条目（排除头与废弃项）。"""
        return [
            e
            for e in self.entries
            if not e.is_header and not e.obsolete
        ]

    def add(self, entry: Entry) -> None:
        """加入条目，并在头条目出现时同步解析元数据。"""
        self.entries.append(entry)
        if entry.is_header:
            self.metadata = parse_metadata(entry.msgstr)


def parse_metadata(msgstr: str) -> Dict[str, str]:
    """解析头条目 msgstr 中的 ``Key: Value`` 元数据。

    Args:
        msgstr: 头文件正文，每行一个键值对。

    Returns:
        有序字典（保留出现顺序）形式的元数据。
    """
    result: Dict[str, str] = {}
    for line in msgstr.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        if key:
            result[key] = value.strip()
    return result
