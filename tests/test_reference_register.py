"""Guard the documented seven-chapter audit without relying on private files."""
import json

import pytest

from scripts.audit_chapter_references import (
    CHAPTERS, audit, bib_names, chapter_entries, match_source, source_map, write_reports,
)


def test_registered_chapters_match_in_both_languages(tmp_path):
    rows, used = audit()
    assert {row["chapter"] for row in rows} == set(CHAPTERS)
    assert all(row["citation_lines"] and row["en_citation_lines"] for row in rows)
    assert {row["source_key"] for row in rows} == set(used)
    assert any(row["source_key"] == "chaos" for row in rows)
    write_reports(rows, used, tmp_path)
    assert json.loads((tmp_path / "reference_register.json").read_text(encoding="utf-8")) == rows
    bib = (tmp_path / "chapter_references.bib").read_text(encoding="utf-8")
    assert bib.count("@misc{") == len(used)
    assert "urldate = {None}" not in bib
    assert "editor = {Beyer, B." in bib
    assert bib_names("Forero Cuervo A, de Rooij R, et al.") == "Forero Cuervo, A. and de Rooij, R. and others"
    assert bib_names("European Union") == "{European Union}"


def test_primary_alternate_and_invalid_sources():
    meta = {"study": {"url": "https://example.org/a(1)", "alternate": "https://example.org/copy"},
            "book": {"url": "https://example.org/book"}}
    lookup = source_map(meta)
    pair = "<https://example.org/a(1)> [Copy](https://example.org/copy)"
    assert match_source(pair, lookup) == "study"
    assert match_source("[Copy](https://example.org/copy)", lookup) == "study"
    with pytest.raises(ValueError, match="unregistered URL"):
        match_source(pair + " <https://example.org/missing>", lookup)
    with pytest.raises(ValueError, match="different sources"):
        match_source(pair + " <https://example.org/book>", lookup)
    with pytest.raises(ValueError, match="no clickable source"):
        match_source("plain text", lookup)
    with pytest.raises(ValueError, match="Ambiguous"):
        source_map({**meta, "extra": {"url": meta["study"]["alternate"]}})


def test_sample_markup_is_not_a_citation(tmp_path):
    page = tmp_path / "sample.md"
    content = """```text
[1](#ref-7-1)
```
`[1](#ref-7-1)`
Example [1](#ref-7-1).

## References

<a id="ref-7-1"></a>

[1] A paper. <https://example.org/paper>
"""
    page.write_text(content, encoding="utf-8")
    lookup = {"https://example.org/paper": "study"}
    entries = chapter_entries(page, 7, "References", lookup)
    assert entries["1"][2] == [5]
    page.write_text(content.replace("Example [1](#ref-7-1).", ""), encoding="utf-8")
    with pytest.raises(ValueError, match="uncited"):
        chapter_entries(page, 7, "References", lookup)
