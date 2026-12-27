"""Chapter figures and tables need ordered callouts in running text."""
import re
from pathlib import Path

import pytest

from scripts.book_catalog import without_code

DOCS = Path(__file__).resolve().parents[1] / "docs"
LABELS = {
    "zh": {"fig": "图", "tab": "表"},
    "en": {"fig": r"\b(?:Figs?\.|Figures?)", "tab": r"\bTables?"},
}


def prose(source):
    """Captions, alt text, listings, table cells, and headings are not callouts."""
    body = without_code(source).split('<a id="ref-', 1)[0]
    body = re.sub(r"<!--.*?-->", "", body, flags=re.DOTALL)
    body = re.sub(r"`[^`\n]*`|!\[.*?\]\(.*?\)", "", body)
    for line in body.splitlines():
        if line.lstrip().startswith(("#", "|", "<a ")):
            continue
        if not re.match(r"^\s*\*{1,2}(?:图|表|Fig\.|Figure|Table)\s*(?:\d|FM)", line):
            yield line


def first_mentions(source, language, kind, chapter):
    label = LABELS[language][kind]
    prefix = "FM-" if chapter == "fm" else rf"{chapter}\."
    number = rf"{prefix}(\d+)(?!\d)"
    # Also allow grouped references such as Tables 4.1–4.3 or 图4.1和图4.2.
    pattern = re.compile(
        rf"{label}\s*{number}"
        rf"(?:\s*(–|—|-|至|到|to|和|、|and)\s*(?:{label}\s*)?{number})?"
    )
    seen = {}
    for line in prose(source):
        for match in pattern.finditer(line):
            start, join, end = match.groups()
            seen.setdefault(int(start))
            if end and join in ("–", "—", "-", "至", "到", "to"):
                for item in range(int(start) + 1, int(end)):
                    seen.setdefault(item)
            if end:
                seen.setdefault(int(end))
    return list(seen)


@pytest.mark.parametrize("language", ["zh", "en"])
def test_chapters_and_preface_cite_every_figure_and_table_in_order(language):
    folder = DOCS / language
    for page in [folder / "preface.md", *sorted(folder.glob("part*/ch*.md"))]:
        chapter = "fm" if page.stem == "preface" else str(int(page.stem[2:4]))
        source = page.read_text(encoding="utf-8")
        for kind in LABELS[language]:
            anchors = re.findall(rf'<a id="{kind}-{chapter}-(\d+)"></a>', without_code(source))
            expected = [int(number) for number in anchors]
            actual = first_mentions(source, language, kind, chapter)
            assert actual == expected, (page, kind, expected, actual)


def test_callouts_are_prose_in_first_mention_order():
    text = """
## Table 4.1
![Table 4.1](figure.svg)
**Table 4.1** Caption
| Table 4.1 |
`Table 4.1`
```text
Table 4.1
```
<!-- Table 4.1 -->
Table 4.2 is discussed before Tables 4.1–4.3. Table 4.2 appears again.
Table 14.1 belongs to a different chapter.
图4.1至图4.3与表4.1给出不同信息。
"""
    assert first_mentions(text, "en", "tab", "4") == [2, 1, 3]
    assert first_mentions(text, "zh", "fig", "4") == [1, 2, 3]
    assert first_mentions(text, "zh", "tab", "4") == [1]
