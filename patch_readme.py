import sys

PATH = "README.md"
t = open(PATH, encoding="utf-8").read()

def replace_exact(text, old, new, expected):
    n = text.count(old)
    if n != expected:
        sys.exit(f"expected {expected} match(es), found {n}: {old[:60]!r}")
    return text.replace(old, new)

# 1. Leftover ifmatch references -> __ifmatch
t = replace_exact(t, "| `re` | `rmatch`, `ifmatch` | see 11.3 and 11.4 |",
                  "| `re` | `__rmatch`, `__ifmatch` | see 11.3 and 11.4 |", 1)
t = replace_exact(t, "| `re` | `rmatch`, `ifmatch` | см. 11.3 и 11.4 |",
                  "| `re` | `__rmatch`, `__ifmatch` | см. 11.3 и 11.4 |", 1)
t = replace_exact(t, "ifmatch hello h~llo yes no    prints yes",
                  "if (__ifmatch hello h~llo) yes no    prints yes", 1)
t = replace_exact(t, "ifmatch cat dog||cat found missing    prints found",
                  "if (__ifmatch cat dog||cat) found missing    prints found", 1)
t = replace_exact(t, "ifmatch hello h~llo yes no    печатает yes",
                  "if (__ifmatch hello h~llo) yes no    печатает yes", 1)
t = replace_exact(t, "ifmatch cat dog||cat found missing    печатает found",
                  "if (__ifmatch cat dog||cat) found missing    печатает found", 1)

# 2. Links to the four guides in docs/
en_links = (
    "\n## Guides\n\n"
    "- [Regex](docs/regex.md)\n"
    "- [Delays and Bounded Recursion](docs/delays-and-recursion.md)\n"
    "- [Math and Conditionals](docs/math-and-conditionals.md)\n"
    "- [Multiple inputs and /newenv](docs/multiple-inputs.md)\n\n"
)
ru_links = (
    "\n## Руководства\n\n"
    "- [Регулярные выражения](docs/regex.md)\n"
    "- [Задержки и ограниченная рекурсия](docs/delays-and-recursion.md)\n"
    "- [Арифметика и условия](docs/math-and-conditionals.md)\n"
    "- [Несколько входных данных и /newenv](docs/multiple-inputs.md)\n\n"
)
t = replace_exact(t, "[Back to top](#top)", en_links + "[Back to top](#top)", 1)
t = replace_exact(t, "[Наверх](#top)", ru_links + "[Наверх](#top)", 1)

open(PATH, "w", encoding="utf-8").write(t)
print("patched README.md:", len(t.encode("utf-8")), "bytes")
