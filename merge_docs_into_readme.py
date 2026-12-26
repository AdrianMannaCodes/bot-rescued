# Merges the four docs/*.md guides into README.md as sections 16-19 in English and Russian,
# updates both table-of-contents lists, and removes the earlier "Guides" link blocks.
# Run from the repo root: python3 merge_docs_into_readme.py
# It writes README.md in place. Every replacement must match exactly once or it stops.
import sys

README = "README.md"

DOCS = [
    # id, number, EN title, RU title, file
    ("regex", 16, "Regex", "Регулярные выражения", "docs/regex.md"),
    ("delays", 17, "Delays and Bounded Recursion", "Задержки и ограниченная рекурсия", "docs/delays-and-recursion.md"),
    ("math", 18, "Math and Conditionals", "Арифметика и условия", "docs/math-and-conditionals.md"),
    ("multi", 19, "Multiple inputs and /newenv", "Несколько входных данных и /newenv", "docs/multiple-inputs.md"),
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


def rep(text, old, new, count=1):
    n = text.count(old)
    if n != count:
        sys.exit(f"expected {count} match(es), found {n}: {old[:60]!r}")
    return text.replace(old, new)


t = open(README, encoding="utf-8").read()

# 1. Remove the link-only "Guides" blocks added earlier.
t = rep(t, "\n## Guides\n\n- [Regex](docs/regex.md)\n- [Delays and Bounded Recursion](docs/delays-and-recursion.md)\n- [Math and Conditionals](docs/math-and-conditionals.md)\n- [Multiple inputs and /newenv](docs/multiple-inputs.md)\n\n", "\n")
t = rep(t, "\n## Руководства\n\n- [Регулярные выражения](docs/regex.md)\n- [Задержки и ограниченная рекурсия](docs/delays-and-recursion.md)\n- [Арифметика и условия](docs/math-and-conditionals.md)\n- [Несколько входных данных и /newenv](docs/multiple-inputs.md)\n\n", "\n")

# 2. Build the English and Russian sections from the docs files.
en_parts, ru_parts = [], []
for doc_id, num, en_title, ru_title, path in DOCS:
    text = open(path, encoding="utf-8").read()
    en_parts.append(f'<a id="en-{doc_id}"></a>\n\n## {num}. {en_title}\n\n{body(text, "en")}\n')
    ru_parts.append(f'<a id="ru-{doc_id}"></a>\n\n## {num}. {ru_title}\n\n{body(text, "ru")}\n')

t = rep(t, "[Back to top](#top)", "\n".join(en_parts) + "\n[Back to top](#top)")
t = rep(t, "[Наверх](#top)", "\n".join(ru_parts) + "\n[Наверх](#top)")

# 3. Table-of-contents entries.
t = rep(t, "15. [Examples](#en-examples)\n", "15. [Examples](#en-examples)\n" + "".join(f"{num}. [{en}](#en-{i})\n" for i, num, en, _, _ in DOCS))
t = rep(t, "15. [Примеры](#ru-examples)\n", "15. [Примеры](#ru-examples)\n" + "".join(f"{num}. [{ru}](#ru-{i})\n" for i, num, _, ru, _ in DOCS))

open(README, "w", encoding="utf-8").write(t)
print("merged README.md:", len(t.encode("utf-8")), "bytes")
