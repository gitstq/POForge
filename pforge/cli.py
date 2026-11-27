"""POForge 命令行入口。

子命令：parse / audit / coverage / compile / decompile / merge / format / version
所有命令支持从文件读取，输出确定、可被 CI 消费。
"""

from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from . import __version__
from .audit import audit
from .coverage import coverage
from .merge import merge
from .mo import compile_mo, decompile_mo
from .parser import parse
from .report import render_audit, render_coverage
from .writer import serialize


def build_parser() -> argparse.ArgumentParser:
    """构建 argparse 解析器。"""
    p = argparse.ArgumentParser(
        prog="pforge",
        description="POForge - zero-dependency GNU gettext PO/POT/MO toolkit",
    )
    sub = p.add_subparsers(dest="command", required=True)

    # parse: PO -> JSON 清单
    sp = sub.add_parser("parse", help="parse PO/POT into a JSON manifest")
    sp.add_argument("input", help="input .po/.pot file")
    sp.add_argument("-o", "--output", help="output file (default: stdout)")

    # audit: 质量审计
    sp = sub.add_parser("audit", help="audit translation quality")
    sp.add_argument("input", help="input .po/.pot file")
    sp.add_argument("-f", "--format", choices=["text", "json", "sarif"], default="text")
    sp.add_argument("--no-placeholders", action="store_true")
    sp.add_argument("--no-fuzzy", action="store_true")
    sp.add_argument("--no-untranslated", action="store_true")
    sp.add_argument("--no-duplicates", action="store_true")
    sp.add_argument("--fail-on-error", action="store_true",
                    help="exit 1 if any error-level issue is found (CI gate)")

    # coverage: 覆盖率
    sp = sub.add_parser("coverage", help="translation coverage statistics")
    sp.add_argument("input", help="input .po/.pot file")
    sp.add_argument("-f", "--format", choices=["text", "json"], default="text")

    # compile: PO -> MO
    sp = sub.add_parser("compile", help="compile PO into MO binary")
    sp.add_argument("input", help="input .po file")
    sp.add_argument("-o", "--output", required=True, help="output .mo file")

    # decompile: MO -> PO
    sp = sub.add_parser("decompile", help="decompile MO binary into PO")
    sp.add_argument("input", help="input .mo file")
    sp.add_argument("-o", "--output", help="output .po file (default: stdout)")

    # merge: POT + PO -> PO
    sp = sub.add_parser("merge", help="update PO from POT template")
    sp.add_argument("template", help="reference .pot template")
    sp.add_argument("target", help="existing .po to update")
    sp.add_argument("-o", "--output", help="output .po file (default: stdout)")
    sp.add_argument("--no-fuzzy", action="store_true",
                    help="do not mark changed entries as fuzzy")

    # format: 规范化 PO
    sp = sub.add_parser("format", help="normalize PO formatting")
    sp.add_argument("input", help="input .po/.pot file")
    sp.add_argument("-o", "--output", help="output file (default: stdout)")
    sp.add_argument("--width", type=int, default=78)

    sp = sub.add_parser("version", help="print version")
    return p


def _read(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def _write(text: str, path: Optional[str]) -> None:
    if path:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    else:
        sys.stdout.write(text)


def main(argv: Optional[List[str]] = None) -> int:
    """CLI 主入口，返回进程退出码。"""
    args = build_parser().parse_args(argv)

    if args.command == "version":
        print(__version__)
        return 0

    if args.command == "parse":
        import json
        cat = parse(_read(args.input), filename=args.input)
        manifest = {
            "source": args.input,
            "metadata": cat.metadata,
            "entries": [
                {
                    "msgid": e.msgid,
                    "msgstr": e.msgstr,
                    "msgctxt": e.msgctxt,
                    "msgid_plural": e.msgid_plural,
                    "msgstr_plural": e.msgstr_plural,
                    "flags": e.flags,
                    "obsolete": e.obsolete,
                    "translated": e.translated,
                }
                for e in cat.entries
            ],
        }
        _write(json.dumps(manifest, ensure_ascii=False, indent=2), args.output)
        return 0

    if args.command == "audit":
        cat = parse(_read(args.input), filename=args.input)
        rep = audit(
            cat,
            check_placeholders=not args.no_placeholders,
            check_fuzzy=not args.no_fuzzy,
            check_untranslated=not args.no_untranslated,
            check_duplicates=not args.no_duplicates,
        )
        sys.stdout.write(render_audit(rep, args.format))
        if args.fail_on_error and rep.errors:
            return 1
        return 0

    if args.command == "coverage":
        cat = parse(_read(args.input), filename=args.input)
        sys.stdout.write(render_coverage(coverage(cat), args.format))
        return 0

    if args.command == "compile":
        cat = parse(_read(args.input), filename=args.input)
        data = compile_mo(cat)
        with open(args.output, "wb") as f:
            f.write(data)
        print(f"compiled {len(cat.entries)} entries -> {args.output}", file=sys.stderr)
        return 0

    if args.command == "decompile":
        with open(args.input, "rb") as f:
            cat = decompile_mo(f.read())
        _write(serialize(cat), args.output)
        return 0

    if args.command == "merge":
        tpl = parse(_read(args.template), filename=args.template)
        tgt = parse(_read(args.target), filename=args.target)
        merged = merge(tpl, tgt, fuzzy_on_change=not args.no_fuzzy)
        _write(serialize(merged), args.output)
        return 0

    if args.command == "format":
        cat = parse(_read(args.input), filename=args.input)
        _write(serialize(cat, width=args.width), args.output)
        return 0

    return 2


if __name__ == "__main__":
    sys.exit(main())
