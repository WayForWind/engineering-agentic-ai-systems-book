"""Check the bilingual source register for chapters 5–8 and 28–30, offline."""
from __future__ import annotations

import argparse
import json
import re
from html import unescape
from pathlib import Path

from markdown import markdown

if __package__:
    from .book_catalog import without_code
else:
    from book_catalog import without_code

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "editorial/chapter_references"
CHAPTERS = (5, 6, 7, 8, 28, 29, 30)


def source_map(metadata):
    """A publisher link and an author's copy can identify the same record."""
    lookup = {}
    for key, record in metadata.items():
        for url in (record["url"], record.get("alternate")):
            if url and lookup.setdefault(url, key) != key:
                raise ValueError(f"Ambiguous source URL: {url}")
    return lookup


def match_source(entry, lookup):
    links = [unescape(href) for href in re.findall(r'href="(https?://[^"]+)"', markdown(entry))]
    if not links:
        raise ValueError("no clickable source")
    missing = [url for url in links if url not in lookup]
    if missing:
        raise ValueError(f"unregistered URL: {', '.join(missing)}")
    keys = {lookup[url] for url in links}
    if len(keys) != 1:
        raise ValueError(f"links identify different sources: {sorted(keys)}")
    return keys.pop()


def chapter_entries(path, chapter, heading, lookup):
    text = without_code(path.read_text(encoding="utf-8"))
    body, sep, refs = text.partition(f"## {heading}\n")
    if not sep:
        raise ValueError(f"{path.name}: missing {heading}")
    body = re.sub(r"`[^`\n]+`", "", body)
    anchors = re.findall(r'<a id="ref-(\d+-\d+)"></a>', refs)
    entries = re.findall(r"^\[(\d+)\] (.+)$", refs, re.M)
    expected = [str(i) for i in range(1, len(entries) + 1)]
    if (not expected or [label for label, _ in entries] != expected
            or anchors != [f"{chapter}-{label}" for label in expected]):
        raise ValueError(f"{path.name}: reference anchors and entries differ")
    positions = {label: [] for label in expected}
    for line_number, line in enumerate(body.splitlines(), 1):
        for label, target in re.findall(r"\[(\d+)\]\(#ref-([^)]+)\)", line):
            if label not in positions or target != f"{chapter}-{label}":
                raise ValueError(f"{path.name}:{line_number}: unresolved citation {label}/{target}")
            positions[label].append(line_number)
    result = {}
    for label, text in entries:
        if not positions[label]:
            raise ValueError(f"{path.name}: uncited reference {label}")
        try:
            key = match_source(text, lookup)
        except ValueError as exc:
            raise ValueError(f"{path.name} [{label}]: {exc}") from exc
        result[label] = (key, text, positions[label])
    return result


def audit(root=ROOT):
    metadata = json.loads((root / "manuscript_metadata/chapter_references.json").read_text(encoding="utf-8"))
    lookup = source_map(metadata)
    registers, used = [], {}
    for n in CHAPTERS:
        paths = {}
        for lang in ("zh", "en"):
            matches = list((root / "docs" / lang).glob(f"part*/ch{n:02d}_*.md"))
            if len(matches) != 1:
                raise ValueError(f"{lang} chapter {n}: expected one file, got {len(matches)}")
            paths[lang] = matches[0]
        zh = chapter_entries(paths["zh"], n, "参考文献", lookup)
        en = chapter_entries(paths["en"], n, "References", lookup)
        if zh.keys() != en.keys():
            raise ValueError(f"Chapter {n}: bibliography labels differ")
        for label, (key, text, lines) in zh.items():
            en_key, en_text, en_lines = en[label]
            if key != en_key or len(lines) != len(en_lines):
                raise ValueError(f"Chapter {n} [{label}]: source or citation count differs")
            used[key] = metadata[key]
            registers.append({
                "chapter": n, "id": label, "source_key": key, **metadata[key],
                "file": paths["zh"].relative_to(root).as_posix(),
                "citation_lines": lines, "reference": text,
                "en_file": paths["en"].relative_to(root).as_posix(),
                "en_citation_lines": en_lines, "en_reference": en_text,
            })
    return registers, used


def bib_names(value):
    """Write the register's 'Family I J' form as BibTeX 'Family, I. J.'."""
    names = []
    for name in value.split(", "):
        parts = re.fullmatch(r"(.+?) ((?:[A-Z] )*[A-Z])", name)
        if name == "et al.":
            names.append("others")
        elif parts:
            names.append(parts[1] + ", " + " ".join(f"{i}." for i in parts[2].split()))
        else:
            names.append("{" + name + "}")
    return " and ".join(names)


def write_reports(registers, used, destination):
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "reference_register.json").write_text(
        json.dumps(registers, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report = [
        "# 第5至8章、第28至30章中英文参考文献登记核对", "",
        f"共 {len(registers)} 个章末编号，对应 {len(used)} 项来源。每个编号各有中文和英文位置。",
        "本次离线检查核对编号、可点击来源与正文引用次数。历史记录中的核读范围和日期按原记录保留。"
        "缺少独立日期的条目不从版本号或文件日期推算。", "",
    ]
    bib = []
    for key, detail in sorted(used.items()):
        report += [f'## {detail["title"]}', "", f'- {detail["author"]}（{detail["year"]}）',
                   f'- 主地址为 <{detail["url"]}>', f'- {detail["scope"]}',
                   f'- 历史核查日期为 {detail.get("checked_at") or "未单列"}',
                   f'- {detail["verification"]}', ""]
        if detail.get("alternate"):
            report += [f'备选入口为 <{detail["alternate"]}>', ""]
        fields = {detail.get("role", "author"): bib_names(detail["author"]),
                  "title": detail["title"], "url": detail["url"], "note": detail.get("venue", detail["kind"])}
        if detail.get("checked_at") and not any(k in detail["kind"] for k in ("论文", "专著", "框架", "法规")):
            fields["urldate"] = detail["checked_at"]
        if detail["year"].isdigit():
            fields["year"] = detail["year"]
        bib.append("@misc{" + key + ",\n" + ",\n".join(
            "  " + k + " = {" + v + "}" for k, v in fields.items()) + "\n}")
    (destination / "references_checked.md").write_text("\n".join(report), encoding="utf-8")
    (destination / "chapter_references.bib").write_text("\n\n".join(bib) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="validate without writing local reports")
    args = parser.parse_args()
    try:
        registers, used = audit()
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    if not args.check:
        write_reports(registers, used, OUT)
    print(json.dumps({"chapter_entries": len(registers), "unique_sources": len(used), "errors": []}))


if __name__ == "__main__":
    main()
