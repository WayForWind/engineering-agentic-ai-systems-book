"""Rebuild reader indexes from English chapters with numbered exhibits and references."""

import argparse
import re
from collections import defaultdict
from pathlib import Path

from book_catalog import index_name, relocated_links, without_code

EN = Path(__file__).resolve().parents[1] / "docs/en"


# A subject index can cover more concepts than the six keywords on a chapter.
# Keep these additional entry points available when a chapter has additional searchable concepts.
ADDITIONAL_TOPICS = {
    5: ["Few-shot examples"],
    6: ["Function calling"],
    8: ["Reasoning artifacts"],
    14: ["Provenance", "Validity interval"],
    15: ["Semantic memory", "Procedural memory"],
    17: ["Rollback"],
    18: ["Role"],
    19: ["Coordination", "Consistency"],
    20: ["Disagreement", "Abstention"],
    21: ["Observation", "Distribution shift"],
    23: ["Deterministic reducer", "Reconnection reconciliation"],
    24: ["High/low buffer watermarks", "Stale-output cleanup"],
    25: ["Real-time coordination", "Version fencing", "Adaptive interruption"],
    26: ["Behavioral constraint", "Reproducibility"],
    27: ["Concurrency", "Queueing", "Cost per successful task"],
    28: ["Fault classification"],
    29: ["Unauthorized actions", "Incident response"],
    30: ["Release manifests", "Auditing"],
    33: ["RACI"],
    34: ["Cancellation generation"],
    35: ["Social intelligence", "Institutional governance"],
    36: ["Content digest", "Provenance"],
    37: ["Test double", "Idempotency"],
    38: ["Baseline governance", "Trajectory projection and diff", "Blast radius"],
    39: ["Deployment tier", "Environment stage", "Positive and negative smoke checks", "Engineering capstone"],
}


def lead_author(entry):
    """Extract the printed lead name, keeping organizational names intact."""
    text = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", entry).strip("* ")
    if text.startswith("Carlos E. Jimenez,"):
        return "Jimenez C E"
    match = re.match(r"^([\w’'-]+), ((?:[A-Z]\. *)+)", text)
    if match:
        return match[1] + " " + " ".join(re.findall(r"[A-Z]", match[2]))
    # A period inside a dotted abbreviation such as U.S. does not end the name.
    name = re.split(r", | \(|(?<!\b[A-Z]\.[A-Z])\. | & | \*| \[", text, 1)[0].strip(" .*")
    name = re.sub(r" et al$", "", name)
    compact = re.fullmatch(r"([\w’'-]+) ([A-Z]{2,3})", name)
    if compact:
        return compact[1] + " " + " ".join(compact[2])
    return name


def generate():
    figures = ["# Figures and Tables", ""]
    references = ["# Reference Index", "",
                  "This index preserves the numbering, editions, and access dates of the bibliographies "
                  "in all 39 chapters. A work may appear in several chapters or in more than one edition. "
                  "Each number links to the relevant chapter entry. For a guide by topic, see "
                  "[Appendix H](appendix_h_reading.md).", "",
                  "An entry records the source cited. It does not establish independent replication of a "
                  "result. Access and verification dates refer to the original checks.", ""]
    names = defaultdict(list)
    topics = defaultdict(list)
    spellings = {}
    preface = (EN / "preface.md").read_text(encoding="utf-8")
    caption = re.search(r"^\*\*Fig\. FM-1\*\*\s+(.+)", preface, re.M)
    if not caption or 'id="fig-fm-1"' not in preface:
        raise ValueError("preface.md: missing anchor or caption for fig-fm-1")
    figures.extend([f"[Fig. FM-1](preface.md#fig-fm-1) {caption[1]}", ""])
    figures.extend(["The entries follow the nine parts of the book. Each number links to the figure or table "
                    "in context, including its sources and conditions of use. Page numbers depend on final "
                    "typesetting. Permissions must be checked for each asset separately from the code license.", ""])
    for path in sorted(EN.glob("part*/ch*.md")):
        source = path.read_text(encoding="utf-8")
        if "Writing scaffold:" in source:
            continue
        text = without_code(source)
        number = int(path.name[2:4])
        target = path.relative_to(EN).as_posix()
        heading = re.search(r"^# (.+)", text, re.M)[1]
        section = [f"## [{heading}]({target})", ""]
        figures.extend(section)
        references.extend(section)
        figures.extend(["| Item | Caption |", "| --- | --- |"])
        seen = set()
        for kind, index, title in re.findall(
                rf"^\*\*(Fig\.|Figure|Table) {number}\.(\d+)\*\*\s+(.+)", text, re.M):
            key = "tab" if kind == "Table" else "fig"
            anchor = f"{key}-{number}-{index}"
            caption = relocated_links(title, target).replace("|", r"\|")
            figures.append(f"| [{kind} {number}.{index}]({target}#{anchor}) | {caption} |")
            seen.add(anchor)
        figures.append("")
        _, marker, bibliography = text.partition("## References\n")
        if not marker:
            raise ValueError(f"{path.name}: missing References heading")
        note = bibliography.split("<a id=", 1)[0].strip()
        if note:
            references.extend([relocated_links(note, target), ""])
        for index, entry in re.findall(r"^\[(\d+)\] (.+)", bibliography, re.M):
            anchor = f"ref-{number}-{index}"
            references.extend([f"[[{index}]({target}#{anchor})] {relocated_links(entry, target)}", ""])
            names[index_name(lead_author(entry), entry)].append(f"[{number}.{index}]({target}#{anchor})")
            seen.add(anchor)
        anchors = re.findall(r'<a id="((?:ref|fig|tab)-\d+-\d+)"></a>', text)
        if not anchors or len(anchors) != len(seen) or set(anchors) != seen:
            raise ValueError(f"{path.name}: check labels and anchors {set(anchors) ^ seen}")
        keywords = re.search(r"^(?:## Keywords|\*\*Keywords:\*\*)\s+(.+)", source, re.M | re.I)
        if not keywords:
            raise ValueError(f"{path.name}: missing keywords")
        terms = re.split(r"[,;·]", keywords[1])
        terms.extend(ADDITIONAL_TOPICS.get(number, ()))
        for term in terms:
            term = term.strip(" .*")
            if term:
                label = spellings.setdefault(term.casefold(), term)
                link = f"[{number}]({target})"
                if link not in topics[label]:
                    topics[label].append(link)

    def index(title, intro, items):
        lines = [f"# {title}", "", intro, "", "| Entry | Locations |", "| --- | --- |"]
        for term in sorted(items, key=str.casefold):
            lines.append(f"| {term} | {', '.join(items[term])} |")
        return lines

    pages = {
        "figures_tables": figures,
        "reference_index": references,
        "name_index": index("Name and Organization Index",
                            "Entries identify the first author or issuing body across the 39 chapter bibliographies. "
                            "Verified name variants for the same work and abbreviations of the same organization "
                            "share an entry. Location 12.3 denotes Chapter 12, reference 3. The "
                            "[Reference Index](reference_index.md) preserves chapter attributions and editions. "
                            "For full authorship, consult the original work. Inclusion implies no participation, "
                            "review, or endorsement.", names),
        "topic_index": index("Subject Index", "Chapter keywords link to the corresponding discussions across all nine "
                             "parts. See [Appendix A](appendix_a_terms.md) for definitions and "
                             "[Abbreviations and Symbols](abbreviations.md) for notation.", topics),
    }
    return {EN / f"{key}.md": "\n".join(lines).rstrip() + "\n" for key, lines in pages.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for page, content in generate().items():
        if args.write:
            page.write_text(content, encoding="utf-8")
        elif page.read_text(encoding="utf-8") != content:
            raise SystemExit(f"Stale index: {page.name}. Run scripts/english_indexes.py --write")
