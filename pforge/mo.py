"""GNU MO 二进制编译器与反编译器。

MO 文件格式：32 位魔数 + revision/count + 原串表偏移 + 译文表偏移，
字符串以 NUL 结尾。支持小端与大端，支持复数（NUL 分隔的复数串）。
纯 struct 实现，零依赖。
"""

from __future__ import annotations

import struct
from typing import Dict, List, Tuple

from .model import Catalog, Entry

MAGIC_LE = 0x950412DE
MAGIC_BE = 0xDE120495


def _make_message(entry: Entry) -> Tuple[str, str]:
    """把条目转换为 MO 中的 (原文, 译文) 对。

    头条目译文附带元数据；复数条目用 NUL 连接。
    """
    msgid = entry.msgid
    if entry.has_plural:
        msgid = msgid + "\x00" + (entry.msgid_plural or "")
    if entry.is_header:
        msgstr = entry.msgstr
    elif entry.has_plural:
        parts = [entry.msgstr_plural.get(i, "") for i in sorted(entry.msgstr_plural)]
        msgstr = "\x00".join(parts)
    else:
        msgstr = entry.msgstr
    return msgid, msgstr


def compile_mo(catalog: Catalog) -> bytes:
    """把 Catalog 编译为 MO 字节串（小端）。

    仅编译非 fuzzy、非 obsolete 且已翻译的条目（含 header）。
    """
    pairs: List[Tuple[str, str]] = []
    for entry in catalog.entries:
        if entry.obsolete or entry.fuzzy:
            continue
        if entry.is_header:
            pairs.append(_make_message(entry))
        elif entry.translated:
            pairs.append(_make_message(entry))

    count = len(pairs)
    # 布局：header(28) + 原串表(8*count) + 译文表(8*count) + 字符串池
    keystart = 28
    valuestart = keystart + 8 * count
    string_start = valuestart + 8 * count

    key_offsets: List[Tuple[int, int]] = []
    val_offsets: List[Tuple[int, int]] = []
    pool = bytearray()
    offset = string_start

    for msgid, msgstr in pairs:
        kb = msgid.encode("utf-8") + b"\x00"
        vb = msgstr.encode("utf-8") + b"\x00"
        key_offsets.append((len(kb) - 1, offset))
        pool.extend(kb)
        offset += len(kb)
        val_offsets.append((len(vb) - 1, offset))
        pool.extend(vb)
        offset += len(vb)

    header = struct.pack(
        "<7I", MAGIC_LE, 0, count, keystart, valuestart, 0, 0
    )
    key_table = b"".join(struct.pack("<2I", length, off) for length, off in key_offsets)
    val_table = b"".join(struct.pack("<2I", length, off) for length, off in val_offsets)
    return header + key_table + val_table + bytes(pool)


def decompile_mo(data: bytes) -> Catalog:
    """把 MO 字节串反编译为 Catalog。

    Raises:
        ValueError: 魔数非法或数据截断。
    """
    if len(data) < 28:
        raise ValueError("MO 数据过短，不足 28 字节头")
    magic = struct.unpack("<I", data[:4])[0]
    if magic == MAGIC_LE:
        endian = "<"
    elif magic == MAGIC_BE:
        endian = ">"
    else:
        raise ValueError(f"非法 MO 魔数: 0x{magic:08x}")
    _, revision, count, keystart, valuestart, _, _ = struct.unpack(
        endian + "7I", data[:28]
    )
    if revision != 0:
        raise ValueError(f"不支持的 MO revision: {revision}")

    pairs: List[Tuple[str, str]] = []
    for i in range(count):
        klen, koff = struct.unpack(
            endian + "2I", data[keystart + 8 * i:keystart + 8 * i + 8]
        )
        vlen, voff = struct.unpack(
            endian + "2I", data[valuestart + 8 * i:valuestart + 8 * i + 8]
        )
        msgid = data[koff:koff + klen].decode("utf-8")
        msgstr = data[voff:voff + vlen].decode("utf-8")
        pairs.append((msgid, msgstr))

    catalog = Catalog()
    for msgid, msgstr in pairs:
        entry = Entry()
        if "\x00" in msgid:
            singular, plural = msgid.split("\x00", 1)
            entry.msgid = singular
            entry.msgid_plural = plural
            forms = msgstr.split("\x00")
            entry.msgstr_plural = {i: form for i, form in enumerate(forms)}
        else:
            entry.msgid = msgid
            entry.msgstr = msgstr
        catalog.add(entry)  # add() 会自动解析 header 元数据
    return catalog
