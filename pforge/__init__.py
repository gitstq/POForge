"""POForge — 零依赖、离线优先的 GNU gettext 工具箱。

提供 PO/POT 解析与序列化、MO 编译与反编译、翻译质量审计、
覆盖率统计与目录合并。全部基于 Python 标准库。

Example:
    >>> from pforge import parse, audit, coverage, compile_mo
    >>> cat = parse(open('messages.po').read())
    >>> cov = coverage(cat)
"""

from .audit import AuditReport, Issue, audit, placeholders
from .coverage import Coverage, coverage
from .merge import merge
from .mo import compile_mo, decompile_mo
from .model import Catalog, Entry
from .parser import parse, unescape
from .writer import escape, serialize

__version__ = "1.0.0"
__all__ = [
    "Catalog", "Entry",
    "parse", "serialize", "unescape", "escape",
    "compile_mo", "decompile_mo",
    "audit", "Issue", "AuditReport", "placeholders",
    "coverage", "Coverage",
    "merge",
    "__version__",
]
