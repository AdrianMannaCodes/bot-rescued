import sys
t = open("README.md", encoding="utf-8").read()

def cut(text, start, end):
    s = text.index(start)
    e = text.index(end, s)
    return text[:s] + text[e:]

t = cut(t, '<a id="en-setup"></a>', '[Back to top](#top)')
t = cut(t, '<a id="ru-setup"></a>', '[Наверх](#top)')
t = t.replace('16. [Setup](#en-setup)\n', '')
t = t.replace('16. [Настройка](#ru-setup)\n', '')

pairs = [
 ('`ifmatch s p a b` returns `a` if the pattern matches `s`, and `b` otherwise. It uses the same pattern encoding as `rmatch`.',
  '`__ifmatch s p` returns the Church boolean `true` if the pattern matches `s`, and `false` otherwise. It uses the same pattern encoding as `__rmatch`. Use `if (__ifmatch s p) a b` to choose between two branches.'),
 ('`ifmatch s p a b` возвращает `a`, если шаблон совпадает с `s`, и `b` иначе. Используется то же кодирование шаблона, что и в `rmatch`.',
  '`__ifmatch s p` возвращает церковское булево `true`, если шаблон совпадает с `s`, и `false` иначе. Используется то же кодирование шаблона, что и в `__rmatch`. Для выбора одной из двух веток используйте `if (__ifmatch s p) a b`.'),
]
for old, new in pairs:
    if t.count(old) != 1:
        sys.exit("expected exactly one match: " + old[:40])
    t = t.replace(old, new)

open("README.md", "w", encoding="utf-8").write(t)
print("done", len(t.encode("utf-8")), "bytes")
