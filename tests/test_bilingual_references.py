"""Check in-book evidence links offline in both editions."""

import ast
import re
from collections import Counter
from html import unescape
from pathlib import Path

from markdown import markdown

from scripts.book_catalog import without_code

DOCS = Path(__file__).resolve().parents[1] / "docs"


def source_identifiers(entry):
    """Compare rendered URLs and DOIs without mistaking a DOI parenthesis for a link end."""
    rendered = markdown(entry)
    urls = {unescape(url) for url in re.findall(r'href="(https?://[^"]+)"', rendered)}
    assert urls, f"No clickable source for {entry}"
    # A chapter may link to the proceedings page in Chinese and the DOI in English.
    visible = unescape(re.sub(r"<[^>]+>", " ", rendered))
    dois = re.findall(r"\b10\.\d{4,9}/[-._;()/:A-Za-z0-9]+", " ".join([visible, *urls]))
    return urls | {doi.rstrip(".").casefold() for doi in dois}


def test_source_identity_does_not_truncate_parenthesized_dois():
    doi = "10.1016/S0004-3702(98)00023-X"
    linked = source_identifiers(f"[Article](https://doi.org/{doi})")
    printed = source_identifiers(f"DOI: {doi}. [Author copy](https://example.org/paper)")
    assert linked & printed == {doi.casefold()}


def test_bibliographies_have_matching_in_text_citations():
    usage = {"zh": {}, "en": {}}
    sources = {"zh": {}, "en": {}}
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
                if lang == "en":
                    assert re.match(r"^.+? \((?:\d{4}[a-z]?|n\.d\.)\) \S", entry), (path, label)
                sources[lang][number, label] = source_identifiers(entry)

    assert usage["zh"].keys() == usage["en"].keys()
    for number, zh_counts in usage["zh"].items():
        assert zh_counts == usage["en"][number], f"citation counts differ in chapter {number}"
    assert sources["zh"].keys() == sources["en"].keys()
    for key, identifiers in sources["zh"].items():
        assert identifiers & sources["en"][key], f"No common URL or DOI for {key}"


def test_numbered_tables_start_in_a_separate_markdown_block():
    for path in DOCS.glob("*/part*/ch*.md"):
        body = without_code(path.read_text(encoding="utf-8"))
        lines = body.splitlines()
        headers = [i - 1 for i, line in enumerate(lines) if re.match(r"^\s*\|\s*:?-{3,}", line)]
        assert len(headers) == len(re.findall(r'id="tab-\d+-\d+"', body)), path
        for header in headers:
            assert header > 0 and not lines[header - 1].strip(), (path, header + 1)


def test_bilingual_display_equations_have_matching_numbers():
    for zh in sorted((DOCS / "zh").glob("part*/ch*.md")):
        en = DOCS / "en" / zh.relative_to(DOCS / "zh")
        chapter = int(zh.name[2:4])
        labels = []
        for path in (zh, en):
            text = without_code(path.read_text(encoding="utf-8"))
            blocks = re.split(r"^\$\$[ \t]*$", text, flags=re.M)
            assert len(blocks) % 2 == 1, path
            tags = [re.findall(r"\\tag\{([^}]+)\}", block) for block in blocks[1::2]]
            assert all(len(group) <= 1 for group in tags), path
            numbers = [number for group in tags for number in group]
            assert numbers == re.findall(r"\\tag\{([^}]+)\}", text), path
            assert numbers == [f"{chapter}.{i + 1}" for i in range(len(numbers))], path
            labels.append(tags)  # Include unnumbered displays in the comparison.
        assert labels[0] == labels[1], zh.name


def test_python_listings_match_across_translations():
    """Compare code without executing it. Comments and docstrings can be translated."""
    def listing(path):
        text = path.read_text(encoding="utf-8")
        blocks = re.findall(r"^```python\n(.*?)^```[ \t]*$", text, re.M | re.S)
        # A class or function may continue across blocks separated by prose.
        tree = ast.parse("\n".join(blocks), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)):
                if ast.get_docstring(node, clean=False) is not None:
                    del node.body[0]
        return ast.dump(tree)

    for zh in sorted((DOCS / "zh").glob("part*/ch*.md")):
        en = DOCS / "en" / zh.relative_to(DOCS / "zh")
        assert listing(zh) == listing(en), zh.name


def test_bilingual_numbered_examples_and_listing_captions():
    """One caption per listing, separated from prose even for multi-block programs."""
    for zh in sorted((DOCS / "zh").glob("part*/ch*.md")):
        en = DOCS / "en" / zh.relative_to(DOCS / "zh")
        chapter = int(zh.name[2:4])
        pairs = []
        for path, listing, example in ((zh, "代码清单", "例"), (en, "Listing ", "Example ")):
            lines = without_code(path.read_text(encoding="utf-8")).splitlines()
            captions, examples = [], []
            for i, line in enumerate(lines):
                if line.startswith("*" + listing):
                    number = len(captions) + 1
                    assert re.fullmatch(rf"\*{listing}{chapter}[.-]{number}\s+.+\*", line), (path, line)
                    assert i > 0 and not lines[i - 1].strip(), (path, i + 1)
                    assert i + 1 == len(lines) or not lines[i + 1].strip(), (path, i + 1)
                    captions.append(line)
                elif re.match(rf"\*\*{example}\d+", line):
                    number = len(examples) + 1
                    assert re.match(rf"\*\*{example}{chapter}[.-]{number}\b", line), (path, line)
                    examples.append(line)
            pairs.append((len(captions), len(examples)))
        assert pairs[0] == pairs[1], zh.name
