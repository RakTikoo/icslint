"""Command-line interface for icslint."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from urllib.parse import quote

from . import __version__
from .core import RULES, lint_file
from .report import build_html_report


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="icslint",
        description="Lint iCalendar (.ics) files against the requirements "
        "RFC 5545 actually states and the import failures Google, Outlook "
        "and Apple Calendar are documented to have.",
    )
    sub = p.add_subparsers(dest="command", required=True)
    check = sub.add_parser(
        "check", help="check .ics files and folders")
    check.add_argument("paths", metavar="path", nargs="+",
                       help="a file, or a folder scanned recursively "
                       "for *.ics files")
    check.add_argument("--strict", action="store_true",
                       help="treat warnings as failures too (exit 1)")
    check.add_argument("--format", choices=("text", "json", "sarif", "html"), default="text",
                       help="output format (default: text); html prints one "
                       "self-contained shareable report page")
    return p


def _raise_walk_error(exc: OSError):
    raise exc


def _collect_files(path: str):
    """Resolve the path argument to a list of files to check.

    Returns None if the path does not exist.
    """
    if os.path.isfile(path):
        return [path]
    if os.path.isdir(path):
        found = []
        for root, _dirs, names in os.walk(path, onerror=_raise_walk_error):
            for name in names:
                if name.lower().endswith(".ics"):
                    found.append(os.path.join(root, name))
        return sorted(found)
    return None


def _sarif_payload(findings):
    root = Path.cwd().resolve()
    root_uri = root.as_uri()
    if not root_uri.endswith("/"):
        root_uri += "/"
    artifacts = {}
    for filename in dict.fromkeys(f.file for f in findings):
        path = Path(filename).resolve()
        if path.is_relative_to(root):
            artifacts[filename] = {
                "uri": quote(path.relative_to(root).as_posix()),
                "uriBaseId": "%SRCROOT%",
            }
        else:
            artifacts[filename] = {"uri": path.as_uri()}
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {
                "name": "icslint",
                "rules": [
                    {"id": rule, "shortDescription": {"text": summary}}
                    for rule, (_, _, _, summary) in RULES.items()
                ],
            }},
            "originalUriBaseIds": {"%SRCROOT%": {"uri": root_uri}},
            "results": [
                {
                    "ruleId": f.rule,
                    "level": f.severity.lower(),
                    "message": {"text": f"{f.message} ({f.source})"},
                    "locations": [{"physicalLocation": {
                        "artifactLocation": artifacts[f.file],
                        "region": {"startLine": f.line},
                    }}],
                }
                for f in findings
            ],
        }],
    }


def _run_check(args) -> int:
    files = []
    try:
        for path in args.paths:
            found = _collect_files(path)
            if found is None:
                print(f"icslint: no such file or folder: {path}", file=sys.stderr)
                return 2
            files.extend(found)
        if len(args.paths) > 1:
            # Keep the first spelling of each file for diagnostics.
            unique = {}
            for path in files:
                key = os.path.normcase(os.path.realpath(path))
                unique.setdefault(key, path)
            files = list(unique.values())
        findings = []
        for path in files:
            findings.extend(lint_file(path))
    except OSError as exc:
        print(f"icslint: cannot read {exc.filename or path}: "
              f"{exc.strerror or exc}",
              file=sys.stderr)
        return 2
    if not files and args.format != "sarif":
        print(f"icslint: no .ics files found under {', '.join(args.paths)}")
        return 0
    findings.sort(key=lambda f: f.sort_key())
    errors = sum(1 for f in findings if f.severity == "ERROR")
    warnings = sum(1 for f in findings if f.severity == "WARNING")
    if args.format == "html":
        artefact_parts = []
        for path in files:
            try:
                with open(path, encoding="utf-8", errors="replace") as fh:
                    artefact_parts.append(f"--- {path} ---\n" + fh.read(20000))
            except OSError:
                artefact_parts.append(f"--- {path} ---\n(could not re-read)")
        print(build_html_report(
            tool="icslint", version=__version__,
            repo_url="https://github.com/RakTikoo/icslint",
            verdict_label="FAIL" if errors else "PASS",
            verdict_class="invalid" if errors else "valid",
            summary=(f"Checked {len(files)} file(s): {errors} error(s), "
                     f"{warnings} warning(s)."),
            findings=[
                (f.severity.lower(), f.rule,
                 f"{f.file}:{f.line} [{f.component}] {f.message} ({f.source})")
                for f in findings
            ],
            artefact_label="File(s) checked",
            artefact_text="\n\n".join(artefact_parts)))
    elif args.format == "sarif":
        print(json.dumps(_sarif_payload(findings), indent=2))
    elif args.format == "json":
        payload = {
            "files_checked": len(files),
            "errors": errors,
            "warnings": warnings,
            "findings": [
                {
                    "file": f.file,
                    "line": f.line,
                    "rule": f.rule,
                    "severity": f.severity,
                    "component": f.component,
                    "message": f.message,
                    "source": f.source,
                    "source_type": f.source_type,
                }
                for f in findings
            ],
        }
        print(json.dumps(payload, indent=2))
    else:
        for f in findings:
            print(f"{f.file}:{f.line}: {f.severity} {f.rule} "
                  f"[{f.component}] {f.message} ({f.source})")
        n = len(files)
        if findings:
            print(f"icslint: {n} file{'s' if n != 1 else ''} checked, "
                  f"{errors} error{'s' if errors != 1 else ''}, "
                  f"{warnings} warning{'s' if warnings != 1 else ''}")
        else:
            print(f"icslint: {n} file{'s' if n != 1 else ''} checked, "
                  "no findings")
    if errors or (args.strict and warnings):
        return 1
    return 0


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "check":
        return _run_check(args)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
