"""Regression cases for the English name and organization index."""

from pathlib import Path
import re

import pytest


@pytest.mark.parametrize(
    "entry, expected",
    [
        ("U.S. Securities and Exchange Commission (2021) Investment adviser marketing.",
         "U.S. Securities and Exchange Commission"),
        ("Ahn M et al (2022) Do as I can", "Ahn M"),
        ("Yao S et al. (2023) ReAct", "Yao S"),
        ("Jimenez CE, Yang J (2024) SWE-bench", "Jimenez C E"),
        ("Jimenez, C. E., Yang, J. (2024) SWE-bench", "Jimenez C E"),
        ("Carlos E. Jimenez, John Yang (2024) SWE-bench", "Jimenez C E"),
    ],
)
def test_lead_author(monkeypatch, entry, expected):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from english_indexes import lead_author

    assert lead_author(entry) == expected


def test_english_indexes_track_the_chapter_sources(monkeypatch):
    root = Path(__file__).resolve().parents[1]
    monkeypatch.syspath_prepend(str(root / "scripts"))
    from english_indexes import generate

    for path, expected in generate().items():
        assert path.read_text(encoding="utf-8") == expected, (
            f"Regenerate {path.name} with python scripts/english_indexes.py --write"
        )


def test_bilingual_indexes_preserve_every_bibliography_location():
    """Match lead names by chapter and reference, independently of order or page labels."""
    def locations(language):
        docs = Path(__file__).resolve().parents[1] / "docs" / language
        result = {}
        for row in (docs / "name_index.md").read_text(encoding="utf-8").splitlines():
            for anchor in re.findall(r"#(ref-\d+-\d+)\)", row):
                assert anchor not in result, (language, anchor)
                result[anchor] = row.split("|")[1].strip()
        references = (docs / "reference_index.md").read_text(encoding="utf-8")
        assert sorted(result) == sorted(re.findall(r"#(ref-\d+-\d+)\)", references))
        return result

    assert locations("en") == locations("zh")
