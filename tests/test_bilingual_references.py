"""Check in-book evidence links offline in both editions."""

import re
from collections import Counter
from pathlib import Path

from markdown import markdown

from scripts.book_catalog import without_code

DOCS = Path(__file__).resolve().parents[1] / "docs"


def test_bibliographies_have_matching_in_text_citations():
    usage = {"zh": {}, "en": {}}
    sources = {"zh": set(), "en": set()}
    for lang, heading in (("zh", "参考文献"), ("en", "References")):
        for path in (DOCS / lang).glob("part*/ch*.md"):
            number = int(path.name[2:4])
            text = without_code(path.read_text(encoding="utf-8"))
            body, entries = text.split(f"## {heading}\n")
            # Inline examples can contain array indices and literal citation syntax.
            prose = re.sub(r"`[^`\n]+`", "", body)
            labels = re.findall(r"^\[(\d+)\] ", entries, re.M)
            anchors = re.findall(r'<a id="(ref-\d+-\d+)"></a>', entries)
            expected = [f"ref-{number}-{i}" for i in range(1, len(labels) + 1)]
            assert labels == [str(i) for i in range(1, len(labels) + 1)] and labels, path
            assert anchors == expected, path
            citations = re.findall(r"\[(\d+)\]\(#(ref-\d+-\d+)\)", prose)
            assert all(key == f"ref-{number}-{label}" for label, key in citations), path
            assert {key for _, key in citations} == set(expected), path
            # Translation can reorder sentences, but dropping one of multiple
            # mentions of the same source must not go unnoticed.
            usage[lang][number] = Counter(key for _, key in citations)
            assert not re.search(r"(?<![\[\\])\[\d+\](?![\](])", prose), path

            # A URL printed as prose might look like a link but have no href.
            for label, entry in re.findall(r"^\[(\d+)\] (.+)", entries, re.M):
                if "https://" in entry or "http://" in entry:
                    assert re.search(r'href="https?://', markdown(entry)), (path, label)
                    sources[lang].add((number, label))

    assert usage["zh"].keys() == usage["en"].keys()
    for number, zh_counts in usage["zh"].items():
        assert zh_counts == usage["en"][number], f"citation counts differ in chapter {number}"
    assert sources["zh"] == sources["en"], "source links missing in one edition"


def test_numbered_tables_start_in_a_separate_markdown_block():
    for path in DOCS.glob("*/part*/ch*.md"):
        body = without_code(path.read_text(encoding="utf-8"))
        lines = body.splitlines()
        headers = [i - 1 for i, line in enumerate(lines) if re.match(r"^\s*\|\s*:?-{3,}", line)]
        assert len(headers) == len(re.findall(r'id="tab-\d+-\d+"', body)), path
        for header in headers:
            assert header > 0 and not lines[header - 1].strip(), (path, header + 1)
