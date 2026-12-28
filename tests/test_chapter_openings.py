"""Keep chapter headings and keyword lists visible in both editions."""
import re
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"


def test_bilingual_chapter_openings():
    chapters = sorted((DOCS / "zh").glob("part*/ch*.md"))
    assert len(chapters) == 39
    for n, chapter in enumerate(chapters, 1):
        counts = []
        for lang, title, abstract, keywords, separator in (
            ("zh", f"第{n}章 ", "摘要", "关键词", "；"),
            ("en", f"Chapter {n}: ", "Abstract", "Keywords", " · "),
        ):
            path = DOCS / lang / chapter.parent.name / chapter.name
            text = path.read_text(encoding="utf-8")
            opening, marker, _ = text.partition(f"\n## {n}.1 ")
            assert marker and opening.startswith("# " + title), path
            head, body = opening.split(f"\n## {abstract}\n\n")
            assert not re.search(r"^\*\*[A-Za-z](?!uthor:)", head, re.M), path
            assert len(re.findall(r"^# ", head, re.M)) == 1, path
            summary, terms = body.split(f"\n## {keywords}\n\n")
            assert summary.strip(), path
            line = terms.splitlines()[0]
            items = line.split(separator)
            assert 3 <= len(items) <= 6, path
            assert all(x.strip() == x and x for x in items), path
            assert len({x.casefold() for x in items}) == len(items), path
            if lang == "en":
                assert all(x[0].isupper() for x in items), path
                assert len(summary.split()) <= 200, path
            assert not re.search(r"[,;、（）]|[.。]$", line), path
            counts.append(len(items))
        assert counts[0] == counts[1], chapter


def test_existing_bylines_follow_the_bilingual_author_list():
    """Compare existing credits only. The roster lives in the manuscript."""
    zh = (DOCS / "zh/publication_metadata.md").read_text(encoding="utf-8")
    en = (DOCS / "en/publication_metadata.md").read_text(encoding="utf-8")
    credits = re.search(r"^\*\*作者\*\*\s+([^。\n]+)", zh, re.M)[1]
    authors = [re.fullmatch(r"([^（]+)（([^）]+)）", item).groups() for item in credits.split("、")]
    names_zh, names_en = zip(*authors)
    assert len(set(authors)) == len(authors)
    assert list(names_en) == en.split("**Authors**\n\n")[1].splitlines()[0].split(", ")
    for language, expected in (("zh", names_zh), ("en", names_en)):
        page = (DOCS / language / "authors.md").read_text(encoding="utf-8")
        assert re.findall(r"^\*\*([^*\n]+)\*\*$", page, re.M) == list(expected)

    for path in (DOCS / "zh").glob("part*/ch*.md"):
        other = DOCS / "en" / path.parent.name / path.name
        zh_head = path.read_text(encoding="utf-8").partition("## 摘要")[0]
        en_head = other.read_text(encoding="utf-8").partition("## Abstract")[0]
        zh_authors = re.findall(r"^\*\*作者：(.+?)\*\*$", zh_head, re.M)
        en_authors = re.findall(r"^\*\*Author:\*\* (.+)$", en_head, re.M)
        assert len(zh_authors) == len(en_authors), path
        assert all(pair in authors for pair in zip(zh_authors, en_authors)), path
