# Merges docs/*.md guides into README.md as sections 16-19 (EN and RU) and updates both TOCs.
# Safe to re-run: existing sections 16-19 are replaced, and steps already done are skipped.
# Run from the repo root: python3 merge_docs_into_readme.py
import sys

README = "README.md"

DOCS = [
    # id, number, EN title, RU title, file
    ("regex", 16, "Regex", "Регулярные выражения", "docs/regex.md"),
    ("delays", 17, "Delays and Bounded Recursion", "Задержки и ограниченная рекурсия", "docs/delays-and-recursion.md"),
    ("math", 18, "Math and Conditionals", "Арифметика и условия", "docs/math-and-conditionals.md"),
    ("multi", 19, "Multiple inputs and /newenv", "Несколько входных данных и /newenv", "docs/multiple-inputs.md"),
]

# Link-only blocks from an earlier version. Removed only if still present.
OLD_GUIDES = [
    "\n## Guides\n\n- [Regex](docs/regex.md)\n- [Delays and Bounded Recursion](docs/delays-and-recursion.md)\n- [Math and Conditionals](docs/math-and-conditionals.md)\n- [Multiple inputs and /newenv](docs/multiple-inputs.md)\n\n",
    "\n## Руководства\n\n- [Регулярные выражения](docs/regex.md)\n- [Задержки и ограниченная рекурсия](docs/delays-and-recursion.md)\n- [Арифметика и условия](docs/math-and-conditionals.md)\n- [Несколько входных данных и /newenv](docs/multiple-inputs.md)\n\n",
]


def body(text, lang):
    lines = text.split("\n")
    start = lines.index("## English" if lang == "en" else "## Русский")
    end = lines.index("## Русский") if lang == "en" else len(lines)
    seg = [l for l in lines[start + 1:end] if not l.startswith(("[Наверх]", "[Back to top]"))]
    while seg and seg[-1].strip() in ("", "---"):
        seg.pop()
    while seg and seg[0].strip() == "":
        seg.pop(0)
    return "\n".join(seg)


def count(text, old):
    return text.count(old)


def must_be_one(text, old, label):
    n = count(text, old)
    if n != 1:
        sys.exit(f"{label}: expected 1 match, found {n}: {old[:60]!r}")


def replace_span(text, start_marker, end_marker, new_block, label):
    """Replace everything from start_marker up to (not including) end_marker. Both must occur once."""
    must_be_one(text, end_marker, label + " end marker")
    if count(text, start_marker) == 0:
        # First run: insert before the end marker.
        return text.replace(end_marker, new_block + end_marker)
    must_be_one(text, start_marker, label + " start marker")
    s = text.index(start_marker)
    e = text.index(end_marker)
    if e < s:
        sys.exit(f"{label}: end marker is before start marker")
    return text[:s] + new_block + text[e:]


def add_toc_lines(text, anchor_line, new_lines, probe, label):
    if probe in text:
        return text  # already present
    must_be_one(text, anchor_line, label)
    return text.replace(anchor_line, anchor_line + "".join(new_lines))


def main():
    t = open(README, encoding="utf-8").read()

    # 1. Remove old Guides blocks if present.
    for block in OLD_GUIDES:
        if count(t, block) == 1:
            t = t.replace(block, "\n")
        elif count(t, block) > 1:
            sys.exit("Guides block found more than once")

    # 2. Build EN and RU sections from the docs files.
    en_parts, ru_parts = [], []
    for doc_id, num, en_title, ru_title, path in DOCS:
        text = open(path, encoding="utf-8").read()
        en_parts.append(f'<a id="en-{doc_id}"></a>\n\n## {num}. {en_title}\n\n{body(text, "en")}\n')
        ru_parts.append(f'<a id="ru-{doc_id}"></a>\n\n## {num}. {ru_title}\n\n{body(text, "ru")}\n')

    # 3. Sections 16-19: replace if present, insert before the back-to-top links otherwise.
    t = replace_span(t, '<a id="en-regex"></a>', "[Back to top](#top)",
                     "\n".join(en_parts) + "\n", "EN sections")
    t = replace_span(t, '<a id="ru-regex"></a>', "[Наверх](#top)",
                     "\n".join(ru_parts) + "\n", "RU sections")

    # 4. Table-of-contents entries, added only if missing.
    t = add_toc_lines(
        t, "15. [Examples](#en-examples)\n",
        [f"{num}. [{en}](#en-{i})\n" for i, num, en, _, _ in DOCS],
        "(#en-regex)", "EN TOC")
    t = add_toc_lines(
        t, "15. [Примеры](#ru-examples)\n",
        [f"{num}. [{ru}](#ru-{i})\n" for i, num, _, ru, _ in DOCS],
        "(#ru-regex)", "RU TOC")

    open(README, "w", encoding="utf-8").write(t)
    print("README.md updated:", len(t.encode("utf-8")), "bytes")


if __name__ == "__main__":
    main()
