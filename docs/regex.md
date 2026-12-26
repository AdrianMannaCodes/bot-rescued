# Regex / Регулярные выражения

[English](#english) | [Русский](#русский)

---

## English

The engine has two regex primitives, `__rmatch` and `__ifmatch`. They are not macros in `DEFAULT_ENV_SOURCE`. Only the primitives exist, so `ifmatch` and `rmatch` without the double underscore are not defined unless you define them yourself.

### Arguments

Both take the same two arguments, in this order:

- `haystack`: the string to search.
- `pattern`: the regular expression, written in lambda-friendly syntax.

### Pattern decoding (`_decode_regex`)

The pattern is decoded before it is passed to Python `re.search`:

1. The braille blank `⠀` becomes a space.
2. `~` becomes `.` (any character).
3. `||` becomes a placeholder, then `|` (regex alternation).
4. Any remaining single `|` is replaced alternately with `(` and `)`. So `a|b` becomes `a(b`, which is an invalid pattern. Write `a||b` for alternation.

Because `(`, `)` and `.` cannot be written directly (the tokenizer treats them as syntax), groups and literal dots are not available through this syntax.

The haystack also has `⠀` turned into a space before matching.

### Return values

- `__rmatch haystack pattern` returns the matched text as one name (spaces restored as `⠀`), or `nil` if nothing matches.
- `__ifmatch haystack pattern` returns the Church boolean `true` (`λt. λf. t`) if there is a match, or `false` (`λt. λf. f`) if not.

Because `__ifmatch` returns a Church boolean, you can pass it straight to `if`:

```
if (__ifmatch hello he~lo) yes no
```

This evaluates to the branch `yes`. Note that `format_value` prints `false` as `0`, so read the result with `if` rather than the printed value.

### Errors

An invalid Python regex raises `Invalid regex '<pattern>': <reason>`.

### Examples

```
__rmatch hello he~lo          // matches "hello"
__rmatch hello xyz            // nil
__ifmatch hello ab||he        // true (alternation)
__ifmatch cat dog             // false
```

### Security

The regex primitives run on the host. Patterns are not limited in complexity, so a pathological pattern can be slow.

---

## Русский

В движке есть два регулярных примитива: `__rmatch` и `__ifmatch`. Это не макросы из `DEFAULT_ENV_SOURCE`. Существуют только примитивы, поэтому имена `ifmatch` и `rmatch` без двух подчёркиваний не определены, если вы не определили их сами.

### Аргументы

Оба принимают одинаковые два аргумента в таком порядке:

- `haystack`: строка, в которой ищем.
- `pattern`: регулярное выражение, записанное в синтаксисе, удобном для лямбда-выражений.

### Декодирование шаблона (`_decode_regex`)

Шаблон декодируется перед передачей в Python `re.search`:

1. Брайлевский пробел `⠀` становится обычным пробелом.
2. `~` становится `.` (любой символ).
3. `||` становится `|` (альтернация в регулярном выражении).
4. Оставшиеся одиночные `|` заменяются поочерёдно на `(` и `)`. Поэтому `a|b` превращается в `a(b`, что является некорректным шаблоном. Для альтернации пишите `a||b`.

Поскольку `(`, `)` и `.` нельзя написать напрямую (токенизатор считает их синтаксисом), группы и литеральная точка через этот синтаксис недоступны.

Строка поиска тоже проходит замену `⠀` на пробел.

### Возвращаемые значения

- `__rmatch haystack pattern` возвращает найденный текст как одно имя (пробелы возвращаются как `⠀`) или `nil`, если совпадений нет.
- `__ifmatch haystack pattern` возвращает церковное булево `true` (`λt. λf. t`), если совпадение есть, и `false` (`λt. λf. f`), если нет.

Поскольку `__ifmatch` возвращает церковское булево, его можно сразу передать в `if`:

```
if (__ifmatch hello he~lo) yes no
```

Результат равен ветке `yes`. `format_value` выводит `false` как `0`, поэтому результат лучше проверять через `if`, а не по выводу.

### Ошибки

Некорректное регулярное выражение вызывает `Invalid regex '<pattern>': <причина>`.

### Примеры

```
__rmatch hello he~lo          // совпадение "hello"
__rmatch hello xyz            // nil
__ifmatch hello ab||he        // true (альтернация)
__ifmatch cat dog             // false
```

### Безопасность

Регулярные примитивы выполняются на хост-машине. Сложность шаблона не ограничена, поэтому патологический шаблон может работать медленно.

[Наверх](#regex--регулярные-выражения)
