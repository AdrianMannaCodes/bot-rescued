# bot-rescued

**Jump:** [English](#english) | [Русский](#russian) | [EN contents](#en-toc) | [RU оглавление](#ru-toc)

<a id="top"></a>

---

<a id="english"></a>

# English

[Русская версия ↓](#russian)

<a id="en-toc"></a>

## Table of contents

1. [Overview](#en-overview)
2. [Repository layout](#en-layout)
3. [Interpreter files](#en-files)
4. [Syntax](#en-syntax)
5. [Statements](#en-statements)
6. [Reduction rules](#en-reduction)
7. [Output format](#en-output)
8. [Church encodings and DEFAULT_ENV_SOURCE](#en-church)
9. [Built-in modules and primitives](#en-primitives)
10. [Interactive input](#en-input)
11. [REPL and command line](#en-repl)
12. [Telegram-style bot commands in start.py](#en-bot)
13. [Limitations and known issues](#en-limits)
14. [Examples](#en-examples)
15. [Setup](#en-setup)

<a id="en-overview"></a>

## 1. Overview

Vklambda (also shown as Lambster Calculus in the REPL) is a pure lambda calculus interpreter written in Python. It has two parts:

- `module.py`: parser, substitution, normal order reduction, primitives, and the default environment.
- `run.py`: a file runner and an interactive REPL.

The VK community bot in `MyTool/handlers/start.py` imports `module.py` and exposes the same language in chat, with a custom command feature (`/newenv`).

<a id="en-layout"></a>

## 2. Repository layout

- `MyTool/main.py`: bot entry point. Imports `config` (not committed), registers handlers from `handlers/start.py`, `handlers/echo.py`, `handlers/states.py`, `handlers/states2.py`, `keyboards/project.py`, and runs polling.
- `MyTool/handlers/start.py`: all lambda chat logic. It adds `~/Desktop/Lambda Calculus` to `sys.path` and imports `module`.
- `MyTool/apex.py`: a separate small vkbottle bot (greet, dice, passcode, word count).
- `MyTool/bot_text.py`: static reply strings.
- `MyTool/keyboards/`, `MyTool/handlers/states*.py`, `MyTool/utils/logger.py`: supporting bot modules.
- `bot.xcodeproj/`: Xcode project folder.

The interpreter files `module.py` and `run.py` are not stored in this repository. They must be placed in the `Lambda Calculus` folder on the host.

<a id="en-files"></a>

## 3. Interpreter files

| File | Role |
|---|---|
| `module.py` | Data types `Var`, `Lambda`, `Apply`; `parse`; `evaluate`; `_substitute`; `_expand_env`; `_fresh_var`; `format_value`; `DEFAULT_ENV_SOURCE`; `BUILTIN_MODULES`; primitives `__fetch`, `__rmatch`, `__ifmatch`; `run_source`; `LambdaCalculusError`. |
| `run.py` | `run_file` (runs a file, default `lambda.lc`), `run_repl` (interactive), `read_line_with_autocorrect` (turns typed `\lambda` into `λ` while typing). |

<a id="en-syntax"></a>

## 4. Syntax

### Abstraction

Write an abstraction as `λparam. body`. The lambda character can also be written as `\lambda`, `Λ`, or `𝜆`. `normalize_lambda` converts all of them to `λ` before parsing.

A plain backslash is not a lambda. `\x. x` is not a function, because only the exact text `\lambda` is replaced. Use `λx. x` or `\lambda x. x`.

After `λ` the parameter is the next token, which can be a multi-character name. The `.` must follow the parameter immediately (spaces are allowed). The body extends as far to the right as possible, until an unmatched `)` or the end of the statement.

```
λx. x y        is   λx.(x y)
(λx. x) y      is   application of the identity to y
```

### Application

Application is written by juxtaposition and is left associative: `f a b c` means `((f a) b) c`.

### Parentheses

`(` and `)` group expressions. Parentheses must balance. A missing `)` gives `Missing closing ')'`. An extra `)` gives `Unexpected ')'`.

### Names

A name is any run of characters that does not contain whitespace, `(`, `)`, `λ`, or a dot that follows a lambda parameter. Names like `pair`, `x1`, `hel~o`, `a\b`, `yes?` are all valid.

A `.` that is not directly after a lambda parameter is silently dropped by the tokenizer. So `example.com` is read as two names `example` and `com` applied to each other. Use `\` or `~` inside names where a dot is needed (see section 9).

For the fetch and regex primitives, a braille blank `⠀` (U+2800) stands for a space inside a name.

### Comments

A `//` starts a comment that runs to the end of the line.

<a id="en-statements"></a>

## 5. Statements

The input is split into statements with these rules (`_split_statements`):

- `;` separates statements when it is outside parentheses.
- A newline outside parentheses ends a statement. A lambda or application can continue onto the next line only if an open `(` is still unclosed.
- Each statement is one of the following.

| Form | Meaning |
|---|---|
| `expr` | Evaluates `expr` and prints the formatted result. |
| `name = expr` | Evaluates `expr` to normal form and binds it to `name` in the environment. Prints nothing. |
| `let name = expr` | Same as `name = expr`. The word `let` is removed. |
| `env` | Prints every environment entry as `name:\tvalue`. |
| `import module` | Loads a built-in module's definitions into the environment (see section 9). |

Notes:

- A statement is an assignment if it contains `=` and does not start with `(`. So `(λx. x) = y` is not an assignment.
- The name before `=` cannot contain spaces, parentheses, dots, or `λ`.
- Assignments are evaluated eagerly. `omega = (λx. x x)(λx. x x)` raises a step-limit error at the moment of the assignment.
- Errors are reported as `Line N: <message>`, where `N` is the line where the statement starts.

Example program:

```
// build a number and print it
succ = incr        // alias
let three = succ two
three             // prints 3
```

<a id="en-reduction"></a>

## 6. Reduction rules

The evaluator is `evaluate(expr, env, max_steps=200000)`.

### Strategy: normal order

Each step finds the leftmost outermost beta-redex. The rules in `reduce_once` are:

1. `Apply(Lambda(p, b), a)` becomes `b[p := a]` (beta reduction).
2. If the function part can still reduce, reduce it. Otherwise reduce the argument.
3. The body of a lambda is also reduced. So the result is a full normal form, not just weak head normal form.
4. Special cases for primitives are described in section 9.

The loop stops when no step changes the term. If 200000 steps are not enough, it raises `Evaluation limit reached (possible infinite recursion)`.

### Environment expansion

Before reduction, `_expand_env` replaces each free name that exists in the environment with its stored value. Names bound by a lambda inside the expression shadow environment names.

The special name `coin` is handled here. Each occurrence of `coin` expands to a random choice between `zero` and `one`. Two occurrences in one expression can give different values.

### Substitution and alpha-conversion

`_substitute(expr, x, r)` is capture-avoiding:

- Replacing `x` inside `λx. ...` does nothing, because `x` is shadowed.
- If a binder `p` in the body is a free variable of the replacement `r`, the binder is renamed first. `_fresh_var(p, avoid)` tries `p`, then `p1`, `p2`, and so on, until the name is not in the set of names to avoid.

This is the only renaming. There is no separate alpha-equivalence check.

<a id="en-output"></a>

## 7. Output format

After evaluation, `format_value` tries to recognize common shapes and prints them compactly. Anything else is printed as the fully parenthesized term from `__str__`, for example `(λx. x)`.

| Shape | Printed as |
|---|---|
| `λnil_arg. λt. λf. t` (`nil`, `empty`, `λx. true`) | `nil` |
| `λf. λx. f (f ... x)` with n applications of `f` (any n, including zero) | the number n |
| `λt. λf. t` (`true`) | `true` |
| `λf. λx. (f a) b` style pair shape `λf. ((f a) b)` | `(a, b)` where a and b are formatted recursively |

Warning: `false` is `λt. λf. f`. This has the same shape as the numeral zero, so it prints as `0`, not `false`. `zero` prints as `0` too. This follows from the code in `format_value`; use `iszero` or `if` to tell them apart.

<a id="en-church"></a>

## 8. Church encodings and DEFAULT_ENV_SOURCE

`build_default_env()` evaluates the entries of `DEFAULT_ENV_SOURCE` in order, so later entries can use earlier ones. It then sets `coin` to `zero`, though `coin` is normally intercepted at expansion time (section 6).

### Booleans

| Name | Definition | Notes |
|---|---|---|
| `true` | `λt. λf. t` | prints `true` |
| `false` | `λt. λf. f` | prints `0` (section 7) |
| `and` | `λa. λb. ((a b) a)` | |
| `or` | `λa. λb. ((a a) b)` | |
| `not` | `λb. ((b false) true)` | |
| `if` | `λp. λa. λb. ((p a) b)` | |

### Pairs and lists

| Name | Definition | Notes |
|---|---|---|
| `pair`, `cons` | `λx. λy. λf. ((f x) y)` | identical |
| `first`, `car` | `λp. (p true)` | identical |
| `second`, `cdr` | `λp. (p false)` | identical |
| `nil`, `empty` | `λx. true` | identical; prints `nil` |
| `null`, `isempty` | `λp. (p (λx. λy. false))` | identical; `null nil` is `true` |
| `tree` | `λd. λl. λr. ((pair d) ((pair l) r))` | |
| `datum`, `left`, `right` | `first t`, `first (second t)`, `second (second t)` | |

### Combinators

| Name | Definition |
|---|---|
| `I` | `λx. x` |
| `K` | `λx. λy. x` |
| `S` | `λx. λy. λz. ((x z) (y z))` |
| `B` | `λx. λy. λz. (x (y z))` |
| `C` | `λx. λy. λz. ((x z) y)` |
| `W` | `λx. λy. ((x y) y)` |

### Church numerals

| Name | Definition |
|---|---|
| `zero` | `λf. λx. x` |
| `one` ... `ten` | `λf. λx. f^n x` (n applications of `f`) |
| `incr` | `λn. λf. λy. (f ((n f) y))` (successor) |
| `plus` | `λm. λn. ((m incr) n)` |
| `times` | `λm. λn. ((m (plus n)) zero)` |
| `iszero` | `λn. ((n (λy. false)) true)` |
| `pred` | `λn. λf. λx. (((n (λg. λh. (h (g f)))) (λu. x)) (λu. u))` |
| `sub` | `λm. λn. ((n pred) m)`. This is truncated subtraction: `sub two five` is `0`. |
| `numeq` | `λm. λn. ((and (iszero ((sub m) n))) (iszero ((sub n) m)))` |

There are no negative numbers, no division, and no real numbers.

### Fibonacci

| Name | Definition |
|---|---|
| `fibstep` | `λp. ((pair (second p)) ((plus (first p)) (second p)))` |
| `fib` | `λn. (first ((n fibstep) ((pair zero) one)))` |

`fib n` gives the n-th Fibonacci number with F(0) = 0 and F(1) = 1. It applies `fibstep` n times to the pair (0, 1).

### Peano arithmetic and bijective binary

The source files contain no Peano-style successor/zero types and no bijective base-2 encoding. Numbers are Church numerals only. The earlier README text on these topics was wrong and has been removed.

<a id="en-primitives"></a>

## 9. Built-in modules and primitives

### Modules

`import name` copies the module's definitions into the environment:

| Module | Definitions | Wrapper |
|---|---|---|
| `fetch` | `fetch` | `λu. (__fetch u)` |
| `fetcher` | `fetch` | same as `fetch` |
| `re` | `rmatch`, `ifmatch` | see below |

An unknown module name raises `Unknown module '<name>'`.

### `__fetch` (through `fetch`)

`__fetch` is reduced in this way: its argument is reduced first. Then `_exec_fetch` runs:

1. The argument text is converted to a URL. `⠀` becomes a space. `\` becomes `.`. `~` becomes `=`. Spaces are trimmed.
2. If there is no `http://` or `https://` prefix, `https://` is added.
3. Query parameters after `?` are re-encoded.
4. The page is requested with a `Mozilla/5.0` user agent and an 8 second timeout.
5. `_to_plain_markdown` removes `script`, `style`, and `noscript` blocks, turns `<br>` and block tags into newlines, strips other tags, unescapes HTML, collapses spaces, and drops empty lines. The result is cut to 3000 characters.
6. The result is a single name with spaces replaced by `⠀` and newlines kept as `⠀\n`.

Any failure raises `fetch failed: <reason>`.

Example: `import fetch` then `fetch example\com` requests `https://example.com` (the `\` becomes a dot).

### `__rmatch` (through `rmatch`)

`rmatch s p` searches the string `s` for the regular expression `p` with Python `re.search`.

- If there is a match, the result is the matched text.
- If there is no match, the result is `nil`.

Pattern encoding in `_decode_regex`:

- `~` becomes `.` (any character). Use `~` where you would write a dot.
- `||` becomes a literal `|`, which is regex alternation.
- A single `|` is not alternation. It is replaced by `(` and `)` alternately, so `a|b` becomes `a(b`, which is an invalid regex. Use `||` for alternation.
- `(`, `)`, and `.` cannot be written in the pattern, because the tokenizer removes or splits on them. Groups and literal dots are not available.
- `⠀` in the subject or the pattern becomes a space.

An invalid regex raises `Invalid regex '<pattern>': ...`.

### `__ifmatch` (through `ifmatch`)

`ifmatch s p a b` returns `a` if the pattern matches `s`, and `b` otherwise. It uses the same pattern encoding as `rmatch`.

### Limits of these primitives

The primitives run on the host machine. `fetch` can request any URL the host can reach, so it should not be exposed to untrusted users without restriction.

<a id="en-input"></a>

## 10. Interactive input

When `run_source` receives an `on_input` callback, unbound names in a statement can be supplied at runtime. A name is prompted only if it is:

- a single ASCII letter (for example `a`), or
- a name ending in `?` (for example `x?`), and
- not bound in the environment or by a lambda in the same expression, and
- not `coin` and not one of the primitive names.

Longer unbound names such as `foo` are not prompted. They stay free and print as themselves.

The prompt is `name = ?` in the bot and `name = ` in the REPL and file runner. The value is parsed and evaluated, then stored in the environment.

<a id="en-repl"></a>

## 11. REPL and command line

`run.py` supports these forms:

| Command | Effect |
|---|---|
| `python run.py --repl` | Starts the REPL. The prompt is `λ> `. |
| `python run.py <file>` | Runs a file. |
| `python run.py` | Runs `lambda.lc` in the current directory. |

File mode:

- The file is read as UTF-8. If it contains `\lambda`, `Λ`, or `𝜆`, the file is rewritten in place with `λ` before running.
- Each result line is printed.
- On a language error the program should print to stderr and exit with status 1. See section 13 for a bug that prevents this.

REPL:

- The banner is `Lambster Calculus REPL (type \lambda for λ | env, :quit)`.
- Typing `\lambda` shows `λ` immediately. Ctrl-C clears the line. Ctrl-D exits.
- `:quit` and `:exit` leave the REPL. `env` and `:env` print the environment.
- The environment is shared across lines, so assignments and imports persist for the session.
- When stdin is not a terminal, the line is read with `readline` and no autocorrect is applied.

<a id="en-bot"></a>

## 12. Bot commands in start.py

The VK bot uses the same `module.py`. Its rules are:

- Only human users (positive user id) can use the bot. Bots are rejected.
- A message is treated as lambda code if its first statement parses and it starts with `env`, `coin`, `import `, or contains `(`, `)`, `λ`, `=`, or `;`.
- Messages that start with `/` are commands, not lambda code. Plain-text prompts do not start with `/`.
- Results are joined with new lines. If the input was normalized and had no `;`, the reply shows the normalized form, a `→`, and the result.
- Errors are returned as `Error: <message>`.
- When the evaluator asks for a variable, the bot replies `<var> = ?`. The next message from the same chat supplies the value. A pending request is cleared after success or error.

### /newenv

The bot prompt for lifetime is written in English in the code:

```
⏳ How many hours should <name> live? (1–24)
```

Reply with a whole number from 1 to 24. The confirmation is `✅ Saved <name> for <N>h (in this subcommunity)` or `(in your DM)`.

Syntax:

```
/newenv <name> = <statement1>; <statement2>; ...
/newenv <name> <statement>
/newenv <name> nil
```

- The name may start with `/`. The trigger is the name as typed, lowercased. So if you save `/double`, you call it as `/double`. If you save `double`, you call it as `double`.
- The name must be ASCII letters or digits after the optional `/`. Otherwise you get `Error: Command name must be letters/digits (with optional leading '/').`
- `nil` as the body deletes the command. The reply is `🗑️ Deleted <name>.`
- Each statement is parsed when you save it. `import <module>` is accepted only for names in `BUILTIN_MODULES`.
- Entries live in memory only. Each one expires after the chosen number of hours. They are per chat for group chats and per DM for private chats.

Calling a command: `<trigger> <argument>` applies the stored body to the argument. The argument is appended to the last statement. If the last statement is `name = expr`, the argument is applied to `expr` and the name is printed.

<a id="en-limits"></a>

## 13. Limitations and known issues

### Language

- No division, no negative numbers, no real numbers, no strings beyond names.
- Numerals are Church numerals only. `sub` truncates at zero.
- `false` and `zero` both print as `0`.
- Dots outside a lambda parameter are dropped, so `a.b` is `a b`.
- A plain backslash is not a lambda. Only `\lambda`, `λ`, `Λ`, and `𝜆` are.
- Normal order reduces under binders and also reduces unused arguments. Some terms that have a normal form can be slow, and non-terminating terms hit the 200000 step limit.
- Each reduction step scans the whole term, so large computations are slow.
- Assignments are evaluated immediately.
- Multi-character unbound names are not prompted (section 10).
- Expressions that exceed Python's recursion limit (set to 20000 in `module.py`) raise `RecursionError`, which is not a `LambdaCalculusError`.

### Regex and fetch

- Single `|` does not mean alternation (section 9). Use `||`.
- No groups and no literal dot in patterns.
- `fetch` has no allow list and no authentication, and output is capped at 3000 characters.

### Known bug in run.py

`run.py` catches `module.LambsterError`, but `module.py` defines `LambdaCalculusError`. The `except` clause is evaluated when an error occurs, so an `AttributeError` is raised instead of the intended message. The fix is to change `LambsterError` to `LambdaCalculusError` in both `except` clauses in `run.py`.

### Bot

- All state is in memory. A restart clears custom commands, pending assignments, and pending inputs.
- The bot's `_looks_like_lambda` heuristic decides whether a message is code. Ordinary sentences that contain `(` or `=` may be treated as code.

<a id="en-examples"></a>

## 14. Examples

The outputs below are derived by reading `module.py`. They were not executed in this review. Run them to confirm.

Arithmetic in the REPL:

```
λ> plus two three
5
λ> times two three
6
λ> pred five
4
λ> sub two five
0
λ> fib ten
55
```

Booleans:

```
λ> iszero zero
true
λ> not true
0
λ> numeq two two
true
```

Note that `not true` prints `0`, which is `false` (section 7).

Pairs:

```
λ> first (pair one two)
1
λ> pair one two
(1, 2)
```

An assignment and a free name that is prompted:

```
λ> double = λn. plus n n
λ> double three
6
λ> (plus a) two
a = ?
three
5
```

Regex with the `re` module:

```
λ> import re
λ> rmatch hello hel~o
hello
λ> rmatch hello xyz
nil
λ> ifmatch hello h~llo yes no
yes
```

Regex alternation uses `||`:

```
λ> ifmatch cat dog||cat found missing
found
```

A custom command in the bot (in your DM, lifetime 2 hours):

```
/newenv double = λn. plus n n
```

Reply `2` when asked for hours. Then:

```
double two
4
```

Delete it:

```
/newenv double nil
```

<a id="en-setup"></a>

## 15. Setup

For the VK bot:

1. Put `module.py` and `run.py` in `~/Desktop/Lambda Calculus`, or add that folder to `sys.path`.
2. Install `vkbottle` and `python-dotenv`.
3. Create a `.env` file in `MyTool/` containing `myToken=...` (the code reads `myToken` through `start.py`; `main.py` imports `config.myToken`, which is not committed). Do not commit real tokens. The `MyTool/.env` file in this repository should be treated as sensitive: rotate the token and remove the file from version control if it holds a live token.
4. From `MyTool/`, run `python main.py`.

For the REPL or files:

```
cd "~/Desktop/Lambda Calculus"
python run.py --repl
python run.py program.lc
```

[Back to top](#top)

---

<a id="russian"></a>

# Русский

[English version ↑](#english)

<a id="ru-toc"></a>

## Оглавление

1. [Обзор](#ru-overview)
2. [Структура репозитория](#ru-layout)
3. [Файлы интерпретатора](#ru-files)
4. [Синтаксис](#ru-syntax)
5. [Инструкции](#ru-statements)
6. [Правила редукции](#ru-reduction)
7. [Формат вывода](#ru-output)
8. [Кодировки Чёрча и DEFAULT_ENV_SOURCE](#ru-church)
9. [Встроенные модули и примитивы](#ru-primitives)
10. [Интерактивный ввод](#ru-input)
11. [REPL и командная строка](#ru-repl)
12. [Команды бота в start.py](#ru-bot)
13. [Ограничения и известные проблемы](#ru-limits)
14. [Примеры](#ru-examples)
15. [Настройка](#ru-setup)

<a id="ru-overview"></a>

## 1. Обзор

Vklambda (в REPL называется Lambster Calculus) это интерпретатор чистого лямбда-исчисления на Python. Состоит из двух частей:

- `module.py`: парсер, подстановка, нормальный порядок редукции, примитивы и окружение по умолчанию.
- `run.py`: запуск файлов и интерактивный REPL.

Бот сообщества ВКонтакте в `MyTool/handlers/start.py` импортирует `module.py` и предоставляет тот же язык в чате, а также пользовательские команды (`/newenv`).

<a id="ru-layout"></a>

## 2. Структура репозитория

- `MyTool/main.py`: точка входа бота. Импортирует `config` (не закоммичен), регистрирует обработчики из `handlers/start.py`, `handlers/echo.py`, `handlers/states.py`, `handlers/states2.py`, `keyboards/project.py` и запускает опрос.
- `MyTool/handlers/start.py`: вся логика лямбда-кода в чате. Добавляет `~/Desktop/Lambda Calculus` в `sys.path` и импортирует `module`.
- `MyTool/apex.py`: отдельный небольшой бот vkbottle (приветствие, кубик, пароль, подсчёт слов).
- `MyTool/bot_text.py`: статические строки ответов.
- `MyTool/keyboards/`, `MyTool/handlers/states*.py`, `MyTool/utils/logger.py`: вспомогательные модули бота.
- `bot.xcodeproj/`: папка проекта Xcode.

Файлы интерпретатора `module.py` и `run.py` в этом репозитории не хранятся. Их нужно положить в папку `Lambda Calculus` на машине.

<a id="ru-files"></a>

## 3. Файлы интерпретатора

| Файл | Назначение |
|---|---|
| `module.py` | Типы `Var`, `Lambda`, `Apply`; `parse`; `evaluate`; `_substitute`; `_expand_env`; `_fresh_var`; `format_value`; `DEFAULT_ENV_SOURCE`; `BUILTIN_MODULES`; примитивы `__fetch`, `__rmatch`, `__ifmatch`; `run_source`; `LambdaCalculusError`. |
| `run.py` | `run_file` (запуск файла, по умолчанию `lambda.lc`), `run_repl` (интерактивный режим), `read_line_with_autocorrect` (заменяет набранный `\lambda` на `λ` во время ввода). |

<a id="ru-syntax"></a>

## 4. Синтаксис

### Абстракция

Абстракция записывается как `λпараметр. тело`. Символ лямбды можно также записать как `\lambda`, `Λ` или `𝜆`. `normalize_lambda` заменяет все варианты на `λ` до разбора.

Обычная обратная косая черта лямбдой не является. `\x. x` не является функцией, потому что заменяется только точный текст `\lambda`. Используйте `λx. x` или `\lambda x. x`.

После `λ` параметр это следующий токен, который может быть именем из нескольких символов. Точка должна идти сразу за параметром (пробелы допустимы). Тело тянется вправо как можно дальше, до непарной `)` или конца инструкции.

```
λx. x y        это   λx.(x y)
(λx. x) y      это   применение тождественной функции к y
```

### Применение

Применение записывается через пробел и левоассоциативно: `f a b c` означает `((f a) b) c`.

### Скобки

`(` и `)` группируют выражения. Скобки должны быть сбалансированы. Отсутствующая `)` даёт `Missing closing ')'`, лишняя даёт `Unexpected ')'`.

### Имена

Имя это любая последовательность символов без пробелов, `(`, `)`, `λ` и без точки сразу после параметра лямбды. Имена `pair`, `x1`, `hel~o`, `a\b`, `yes?` допустимы.

Точка, которая не стоит сразу после параметра лямбды, молча удаляется токенизатором. Поэтому `example.com` читается как два имени `example` и `com`, применённые друг к другу. Вместо точки используйте `\` или `~` внутри имён там, где нужна точка (см. раздел 9).

Для примитивов fetch и регулярных выражений пробел внутри имени записывается как символ пустого знака Брайля `⠀` (U+2800).

### Комментарии

`//` начинает комментарий до конца строки.

<a id="ru-statements"></a>

## 5. Инструкции

Ввод делится на инструкции по правилам `_split_statements`:

- `;` разделяет инструкции, если находится вне скобок.
- Перевод строки вне скобок завершает инструкцию. Выражение может продолжиться на следующей строке, только если открытая `(` ещё не закрыта.
- Каждая инструкция имеет один из видов ниже.

| Вид | Значение |
|---|---|
| `выражение` | Вычисляет выражение и печатает результат. |
| `имя = выражение` | Вычисляет выражение до нормальной формы и связывает с `имя` в окружении. Ничего не печатает. |
| `let имя = выражение` | То же, что `имя = выражение`. Слово `let` убирается. |
| `env` | Печатает все записи окружения в виде `имя:\tзначение`. |
| `import модуль` | Загружает определения встроенного модуля в окружение (см. раздел 9). |

Примечания:

- Инструкция считается присваиванием, если содержит `=` и не начинается с `(`. Поэтому `(λx. x) = y` не является присваиванием.
- Имя перед `=` не может содержать пробелы, скобки, точки и `λ`.
- Присваивания вычисляются сразу. `omega = (λx. x x)(λx. x x)` вызывает ошибку лимита шагов в момент присваивания.
- Ошибки выводятся как `Line N: <сообщение>`, где `N` это строка начала инструкции.

Пример программы:

```
// строим число и печатаем его
succ = incr        // синоним
let three = succ two
three             // печатает 3
```

<a id="ru-reduction"></a>

## 6. Правила редукции

Вычислитель это `evaluate(expr, env, max_steps=200000)`.

### Стратегия: нормальный порядок

На каждом шаге находится самый левый внешний бета-редекс. Правила `reduce_once`:

1. `Apply(Lambda(p, b), a)` превращается в `b[p := a]` (бета-редукция).
2. Если функциональная часть ещё может редуцироваться, редуцируется она. Иначе редуцируется аргумент.
3. Тело лямбды тоже редуцируется. Поэтому результат это полная нормальная форма, а не только слабая головная.
4. Особые случаи примитивов описаны в разделе 9.

Цикл останавливается, когда ни один шаг не меняет терм. Если 200000 шагов недостаточно, возникает `Evaluation limit reached (possible infinite recursion)`.

### Расширение окружения

Перед редукцией `_expand_env` заменяет каждое свободное имя, которое есть в окружении, на сохранённое значение. Имена, связанные лямбдой внутри выражения, перекрывают имена окружения.

Особое имя `coin` обрабатывается здесь. Каждое вхождение `coin` раскрывается в случайный выбор между `zero` и `one`. Два вхождения в одном выражении могут дать разные значения.

### Подстановка и α-переименование

`_substitute(expr, x, r)` не допускает захвата переменных:

- Подстановка вместо `x` внутри `λx. ...` ничего не меняет, потому что `x` перекрыт.
- Если связанная переменная `p` в теле является свободной в подставляемом `r`, сначала переименовывается связанная переменная. `_fresh_var(p, avoid)` пробует `p`, затем `p1`, `p2` и так далее, пока имя не окажется вне набора запрещённых имён.

Это единственное переименование. Отдельной проверки α-эквивалентности нет.

<a id="ru-output"></a>

## 7. Формат вывода

После вычисления `format_value` распознаёт распространённые формы и печатает их компактно. Всё остальное печатается как полностью заключённый в скобки терм из `__str__`, например `(λx. x)`.

| Форма | Печатается как |
|---|---|
| `λx. λt. λf. t`-подобная форма, `nil` (`nil`, `empty`, `λx. true`) | `nil` |
| `λf. λx. f (f ... x)` с n применениями `f` (любое n, в том числе ноль) | число n |
| `λt. λf. t` (`true`) | `true` |
| пара вида `λf. ((f a) b)` | `(a, b)`, где a и b форматируются рекурсивно |

Внимание: `false` это `λt. λf. f`. У него та же форма, что у числа ноль, поэтому печатается как `0`, а не `false`. `zero` тоже печатается как `0`. Это следует из кода `format_value`; для различения используйте `iszero` или `if`.

<a id="ru-church"></a>

## 8. Кодировки Чёрча и DEFAULT_ENV_SOURCE

`build_default_env()` вычисляет записи `DEFAULT_ENV_SOURCE` по порядку, поэтому поздние записи могут использовать ранние. Затем устанавливает `coin` в `zero`, хотя обычно `coin` перехватывается при раскрытии окружения (раздел 6).

### Булевы значения

| Имя | Определение | Примечание |
|---|---|---|
| `true` | `λt. λf. t` | печатается как `true` |
| `false` | `λt. λf. f` | печатается как `0` (раздел 7) |
| `and` | `λa. λb. ((a b) a)` | |
| `or` | `λa. λb. ((a a) b)` | |
| `not` | `λb. ((b false) true)` | |
| `if` | `λp. λa. λb. ((p a) b)` | |

### Пары и списки

| Имя | Определение | Примечание |
|---|---|---|
| `pair`, `cons` | `λx. λy. λf. ((f x) y)` | одинаковы |
| `first`, `car` | `λp. (p true)` | одинаковы |
| `second`, `cdr` | `λp. (p false)` | одинаковы |
| `nil`, `empty` | `λx. true` | одинаковы; печатается как `nil` |
| `null`, `isempty` | `λp. (p (λx. λy. false))` | одинаковы; `null nil` даёт `true` |
| `tree` | `λd. λl. λr. ((pair d) ((pair l) r))` | |
| `datum`, `left`, `right` | `first t`, `first (second t)`, `second (second t)` | |

### Комбинаторы

| Имя | Определение |
|---|---|
| `I` | `λx. x` |
| `K` | `λx. λy. x` |
| `S` | `λx. λy. λz. ((x z) (y z))` |
| `B` | `λx. λy. λz. (x (y z))` |
| `C` | `λx. λy. λz. ((x z) y)` |
| `W` | `λx. λy. ((x y) y)` |

### Числа Чёрча

| Имя | Определение |
|---|---|
| `zero` | `λf. λx. x` |
| `one` ... `ten` | `λf. λx. f^n x` (n применений `f`) |
| `incr` | `λn. λf. λy. (f ((n f) y))` (следующее число) |
| `plus` | `λm. λn. ((m incr) n)` |
| `times` | `λm. λn. ((m (plus n)) zero)` |
| `iszero` | `λn. ((n (λy. false)) true)` |
| `pred` | `λn. λf. λx. (((n (λg. λh. (h (g f)))) (λu. x)) (λu. u))` |
| `sub` | `λm. λn. ((n pred) m)`. Это вычитание с усечением: `sub two five` даёт `0`. |
| `numeq` | `λm. λn. ((and (iszero ((sub m) n))) (iszero ((sub n) m)))` |

Отрицательных чисел, деления и вещественных чисел нет.

### Фибоначчи

| Имя | Определение |
|---|---|
| `fibstep` | `λp. ((pair (second p)) ((plus (first p)) (second p)))` |
| `fib` | `λn. (first ((n fibstep) ((pair zero) one)))` |

`fib n` даёт n-е число Фибоначчи, где F(0) = 0 и F(1) = 1. Он применяет `fibstep` n раз к паре (0, 1).

### Арифметика Пеано и биективная двоичная система

В исходных файлах нет пеановских типов «ноль и следующий» и нет биективной двоичной кодировки. Числа это только числа Чёрча. Прежний текст README на эти темы был неверным и удалён.

<a id="ru-primitives"></a>

## 9. Встроенные модули и примитивы

### Модули

`import имя` копирует определения модуля в окружение:

| Модуль | Определения | Обёртка |
|---|---|---|
| `fetch` | `fetch` | `λu. (__fetch u)` |
| `fetcher` | `fetch` | то же, что `fetch` |
| `re` | `rmatch`, `ifmatch` | см. ниже |

Неизвестное имя модуля даёт `Unknown module '<имя>'`.

### `__fetch` (через `fetch`)

`__fetch` редуцируется так: сначала редуцируется аргумент. Затем запускается `_exec_fetch`:

1. Текст аргумента превращается в URL. `⠀` становится пробелом. `\` становится `.`. `~` становится `=`. Пробелы по краям обрезаются.
2. Если нет префикса `http://` или `https://`, добавляется `https://`.
3. Параметры запроса после `?` перекодируются.
4. Страница запрашивается с User-Agent `Mozilla/5.0` и таймаутом 8 секунд.
5. `_to_plain_markdown` удаляет блоки `script`, `style`, `noscript`, превращает `<br>` и блочные теги в переводы строк, убирает остальные теги, раскодирует HTML, сжимает пробелы и удаляет пустые строки. Результат обрезается до 3000 символов.
6. Результат это одно имя, где пробелы заменены на `⠀`, а переводы строк сохраняются как `⠀\n`.

Любая ошибка даёт `fetch failed: <причина>`.

Пример: `import fetch`, затем `fetch example\com` запрашивает `https://example.com` (`\` становится точкой).

### `__rmatch` (через `rmatch`)

`rmatch s p` ищет в строке `s` регулярное выражение `p` через Python `re.search`.

- Если совпадение есть, результат это найденный текст.
- Если совпадения нет, результат это `nil`.

Кодирование шаблона в `_decode_regex`:

- `~` становится `.` (любой символ). Используйте `~` там, где вы написали бы точку.
- `||` становится буквальным `|`, то есть альтернацией регулярного выражения.
- Одиночный `|` альтернацией не является. Он заменяется поочерёдно на `(` и `)`, поэтому `a|b` становится `a(b`, что является некорректным регулярным выражением. Для альтернации используйте `||`.
- `(`, `)` и `.` нельзя записать в шаблоне, потому что токенизатор их удаляет или разбивает по ним. Группы и буквальная точка недоступны.
- `⠀` в строке или шаблоне становится пробелом.

Некорректное регулярное выражение даёт `Invalid regex '<шаблон>': ...`.

### `__ifmatch` (через `ifmatch`)

`ifmatch s p a b` возвращает `a`, если шаблон совпадает с `s`, и `b` в противном случае. Используется то же кодирование шаблона, что и в `rmatch`.

### Ограничения этих примитивов

Примитивы работают на машине хоста. `fetch` может запрашивать любой URL, доступный хосту, поэтому его не следует открывать ненадёжным пользователям без ограничений.

<a id="ru-input"></a>

## 10. Интерактивный ввод

Когда `run_source` получает callback `on_input`, несвязанные имена в инструкции можно задать во время работы. Имя запрашивается, только если оно:

- одна латинская буква (например `a`), или
- имя, оканчивающееся на `?` (например `x?`),
- и не связано в окружении или лямбдой в том же выражении,
- и не является `coin` и не является именем примитива.

Более длинные несвязанные имена, например `foo`, не запрашиваются. Они остаются свободными и печатаются как есть.

Запрос выглядит как `имя = ?` в боте и `имя = ` в REPL и при запуске файла. Значение разбирается, вычисляется и сохраняется в окружении.

<a id="ru-repl"></a>

## 11. REPL и командная строка

`run.py` поддерживает такие вызовы:

| Команда | Действие |
|---|---|
| `python run.py --repl` | Запускает REPL. Приглашение `λ> `. |
| `python run.py <файл>` | Запускает файл. |
| `python run.py` | Запускает `lambda.lc` в текущей папке. |

Режим файла:

- Файл читается как UTF-8. Если в нём есть `\lambda`, `Λ` или `𝜆`, файл перезаписывается на месте с `λ` перед запуском.
- Каждая строка результата печатается.
- При ошибке языка программа должна печатать в stderr и завершаться с кодом 1. Ошибка в коде мешает это сделать (раздел 13).

REPL:

- Баннер: `Lambster Calculus REPL (type \lambda for λ | env, :quit)`.
- Набор `\lambda` сразу показывает `λ`. Ctrl-C очищает строку. Ctrl-D выходит.
- `:quit` и `:exit` выходят из REPL. `env` и `:env` печатают окружение.
- Окружение общее для всех строк, поэтому присваивания и импорты сохраняются на время сессии.
- Если stdin не терминал, строка читается через `readline`, автозамена не применяется.

<a id="ru-bot"></a>

## 12. Команды бота в start.py

Бот ВКонтакте использует тот же `module.py`. Правила:

- Работают только живые пользователи (положительный user id). Боты отклоняются.
- Сообщение считается лямбда-кодом, если его первая инструкция разбирается и оно начинается с `env`, `coin`, `import `, либо содержит `(`, `)`, `λ`, `=` или `;`.
- Сообщения, начинающиеся с `/`, это команды, а не лямбда-код. Обычные запросы не начинаются с `/`.
- Результаты выводятся с переносами строк. Если ввод был нормализован и в нём нет `;`, ответ показывает нормализованную форму, `→` и результат.
- Ошибки возвращаются как `Error: <сообщение>`.
- Когда вычислитель запрашивает переменную, бот отвечает `<переменная> = ?`. Следующее сообщение из того же чата задаёт значение. Ожидание очищается после успеха или ошибки.

### /newenv

Запрос срока жизни в коде написан по-английски:

```
⏳ How many hours should <имя> live? (1–24)
```

По-русски это: «Сколько часов должна жить команда <имя>? (1–24)». Ответьте целым числом от 1 до 24. Подтверждение: `✅ Saved <имя> for <N>h (in this subcommunity)` (в сообществе) или `(in your DM)` (в личных сообщениях).

Синтаксис:

```
/newenv <имя> = <инструкция1>; <инструкция2>; ...
/newenv <имя> <инструкция>
/newenv <имя> nil
```

- Имя может начинаться с `/`. Триггер это имя как набрано, в нижнем регистре. Если сохранить `/double`, вызывать нужно `/double`. Если сохранить `double`, вызывать нужно `double`.
- Имя должно состоять из латинских букв и цифр, после необязательного `/`. Иначе: `Error: Command name must be letters/digits (with optional leading '/').`
- `nil` вместо тела удаляет команду. Ответ: `🗑️ Deleted <имя>.`
- Каждая инструкция разбирается при сохранении. `import <модуль>` принимается только для имён из `BUILTIN_MODULES`.
- Записи хранятся только в памяти. Каждая истекает через выбранное число часов. В групповых чатах они привязаны к чату, в личных сообщениях к ЛС.

Вызов: `<триггер> <аргумент>` применяет сохранённое тело к аргументу. Аргумент добавляется к последней инструкции. Если последняя инструкция имеет вид `имя = выражение`, аргумент применяется к `выражению`, и печатается имя.

<a id="ru-limits"></a>

## 13. Ограничения и известные проблемы

### Язык

- Нет деления, отрицательных чисел, вещественных чисел и строк помимо имён.
- Числа только Чёрча. `sub` усекает до нуля.
- `false` и `zero` оба печатаются как `0`.
- Точки вне параметра лямбды удаляются, поэтому `a.b` это `a b`.
- Обычная обратная косая черта не лямбда. Лямбдами являются только `\lambda`, `λ`, `Λ` и `𝜆`.
- Нормальный порядок редуцирует под связывателями и также редуцирует неиспользуемые аргументы. Некоторые термы с нормальной формой могут считаться медленно, а незавершающиеся термы упираются в лимит 200000 шагов.
- Каждый шаг редукции просматривает весь терм, поэтому большие вычисления медленные.
- Присваивания вычисляются сразу.
- Несвязанные имена из нескольких символов не запрашиваются (раздел 10).
- Выражения, превышающие предел рекурсии Python (в `module.py` он равен 20000), вызывают `RecursionError`, который не является `LambdaCalculusError`.

### Регулярные выражения и fetch

- Одиночный `|` не означает альтернацию (раздел 9). Используйте `||`.
- Нет групп и нет буквальной точки в шаблонах.
- У `fetch` нет списка разрешённых адресов и нет аутентификации. Вывод ограничен 3000 символами.

### Известная ошибка в run.py

`run.py` ловит `module.LambsterError`, но `module.py` определяет `LambdaCalculusError`. Выражение в `except` вычисляется при возникновении ошибки, поэтому вместо нужного сообщения возникает `AttributeError`. Исправление: заменить `LambsterError` на `LambdaCalculusError` в обоих блоках `except` в `run.py`.

### Бот

- Всё состояние в памяти. Перезапуск очищает пользовательские команды, незавершённые присваивания и ожидание ввода.
- Эвристика `_looks_like_lambda` решает, является ли сообщение кодом. Обычные предложения с `(` или `=` могут быть приняты за код.

<a id="ru-examples"></a>

## 14. Примеры

Результаты ниже выведены чтением `module.py`. В этом обзоре их не выполняли. Запустите их, чтобы проверить.

Арифметика в REPL:

```
λ> plus two three
5
λ> times two three
6
λ> pred five
4
λ> sub two five
0
λ> fib ten
55
```

Булевы значения:

```
λ> iszero zero
true
λ> not true
0
λ> numeq two two
true
```

`not true` печатает `0`, то есть `false` (раздел 7).

Пары:

```
λ> first (pair one two)
1
λ> pair one two
(1, 2)
```

Присваивание и запрашиваемое свободное имя:

```
λ> double = λn. plus n n
λ> double three
6
λ> (plus a) two
a = ?
three
5
```

Регулярные выражения с модулем `re`:

```
λ> import re
λ> rmatch hello hel~o
hello
λ> rmatch hello xyz
nil
λ> ifmatch hello h~llo yes no
yes
```

Альтернация в регулярном выражении через `||`:

```
λ> ifmatch cat dog||cat found missing
found
```

Пользовательская команда в боте (в личных сообщениях, срок 2 часа):

```
/newenv double = λn. plus n n
```

На запрос срока ответьте `2`. Затем:

```
double two
4
```

Удалить:

```
/newenv double nil
```

<a id="ru-setup"></a>

## 15. Настройка

Для бота ВКонтакте:

1. Положите `module.py` и `run.py` в `~/Desktop/Lambda Calculus` или добавьте эту папку в `sys.path`.
2. Установите `vkbottle` и `python-dotenv`.
3. Создайте файл `.env` в `MyTool/` с `myToken=...` (код читает `myToken` через `start.py`; `main.py` импортирует `config.myToken`, которого нет в репозитории). Не коммитьте настоящие токены. Файл `MyTool/.env` в этом репозитории нужно считать чувствительным: если в нём рабочий токен, перевыпустите его и уберите файл из систем контроля версий.
4. Из `MyTool/` запустите `python main.py`.

Для REPL и файлов:

```
cd "~/Desktop/Lambda Calculus"
python run.py --repl
python run.py program.lc
```

[Наверх](#top)
