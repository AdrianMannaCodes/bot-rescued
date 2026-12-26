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
3. [Interpreter module](#en-module)
4. [Syntax](#en-syntax)
5. [Abstract syntax tree](#en-ast)
6. [Statements](#en-statements)
7. [Evaluation](#en-evaluation)
8. [Output formatting and value representation](#en-output)
9. [The coin value](#en-coin)
10. [Church environment (DEFAULT_ENV_SOURCE)](#en-church)
11. [Built-in modules and primitives](#en-primitives)
12. [Types of inputs](#en-input)
13. [VK bot commands in start.py](#en-bot)
14. [Limitations and known issues](#en-limits)
15. [Examples](#en-examples)
16. [Regex](#en-regex)
17. [Delays and Bounded Recursion](#en-delays)
18. [Math and Conditionals](#en-math)
19. [Multiple inputs and /newenv](#en-multi)

<a id="en-overview"></a>

## 1. Overview

Vklambda is a pure untyped lambda calculus engine written in Python. It parses a lambda term, reduces it with normal order reduction, and prints the result in a readable form. The engine has no concept of types, and every value is a function.

The engine is used by the VK community bot (built with vkbottle). Users type lambda expressions or statements into a VK chat, and the bot replies with the result. The bot adds per-chat custom commands (`/newenv`) on top of the engine.

<a id="en-layout"></a>

## 2. Repository layout

- `MyTool/main.py`: bot entry point. Imports `config` (not committed), registers handlers from `handlers/start.py`, `handlers/echo.py`, `handlers/states.py`, `handlers/states2.py` and `keyboards/project.py`, then starts polling.
- `MyTool/handlers/start.py`: all lambda chat logic. It adds `~/Desktop/Lambda Calculus` to `sys.path` and imports `module`.
- `MyTool/apex.py`: a separate small vkbottle bot (greeting, dice, passcode, word count). It does not use the engine.
- `MyTool/bot_text.py`: static reply strings.
- `MyTool/keyboards/`, `MyTool/handlers/states*.py`, `MyTool/utils/logger.py`: supporting bot modules.
- `bot.xcodeproj/`: Xcode project folder.

The engine file `module.py` is not stored in this repository. It must be placed in the `Lambda Calculus` folder on the host machine.

<a id="en-module"></a>

## 3. Interpreter module

All engine logic is in `module.py`. The bot uses these public names: `parse`, `evaluate`, `run_source`, `normalize_lambda`, `build_default_env`, `format_value`, `BUILTIN_MODULES`, `LambdaCalculusError`.

The main internal parts are:

| Part | Role |
|---|---|
| `tokenize` | Splits text into tokens: `λ`, `(`, `)`, `.`, and names. |
| `parse` / `parse_expr` | Builds the AST from tokens. |
| `Var`, `Lambda`, `Apply` | The three AST node types (section 5). |
| `_expand_env` | Replaces free names with environment values, and resolves `coin` (sections 7 and 9). |
| `evaluate` / `reduce_once` | Normal order reduction, one step at a time. |
| `_substitute`, `_fresh_var`, `_free_vars` | Capture-avoiding substitution. |
| `_unbound_vars` | Finds the free names that should be asked for as inputs (section 12). |
| `format_value` | Turns a reduced term into a readable value (section 8). |
| `DEFAULT_ENV_SOURCE`, `build_default_env` | The Church encoding library (section 10). |
| `BUILTIN_MODULES`, `_exec_fetch`, `_exec_rmatch`, `_exec_ifmatch` | Optional modules and primitives (section 11). |
| `run_source` | Splits input into statements, asks for inputs, and runs them (sections 6 and 12). |

<a id="en-syntax"></a>

## 4. Syntax

This section explains how text becomes a term. The rules are the ones implemented in `tokenize` and `parse_expr`.

### 4.1 What a lambda abstraction is

An abstraction (also called a lambda or a function) is written `λx. body`. It means: "a function that takes one argument, names it `x`, and returns `body`, where every occurrence of `x` in `body` is replaced by the argument when the function is applied".

- `x` is the parameter. It is a name that stands for the argument.
- `body` is an expression that may use `x`.
- `λ` introduces the parameter. The dot `.` separates the parameter from the body.

For example, `λx. x` is the identity function. Applying it to `y` gives `y`. `λx. λy. x` is a function that takes `x` and returns another function. That inner function ignores its argument and always gives back the first `x`.

The lambda character can be typed as `λ`, `\lambda`, `Λ`, or `𝜆`. `normalize_lambda` converts all of these to `λ` before parsing. A plain backslash by itself is not a lambda: `\x. x` is read as the name `\x`, then a dot that is dropped, then `x`. Use `λx. x` or `\lambda x. x`.

### 4.2 The parameter

The parameter is the single token that comes directly after `λ`. Tokens are separated by whitespace, parentheses, or the `λ` and `.` characters.

- `λx. x` has parameter `x`.
- `λxy. x` has one parameter named `xy`. It is not two parameters. Multi-parameter shorthand like `λx y. x` is not supported and gives the error `Expected '.' after λx`.
- Write nested abstractions instead: `λx. λy. x`.
- Whitespace may appear between `λ` and the parameter: `λ x. x` works.
- The dot must come immediately after the parameter. `λx. x` works. `λx .x` fails, because the space makes the dot a dropped character and the parser sees no dot after `x`.

### 4.3 The body: how far it extends

The body of an abstraction extends as far to the right as possible. It stops only at an unmatched `)` or at the end of the statement.

```
λx. x y          is   λx. (x y)            the body is the application x y
λx. f x λy. y   is   λx. (f x (λy. y))   the body includes everything to the right
(λx. x) y        is   ((λx. x) y)           parentheses end the body early
```

Because the body is greedy, `λx. f x` is not `(λx. f) x`. If you want the lambda to end before a following argument, wrap it in parentheses.

### 4.4 Application: what whitespace means

Application is written by placing two expressions next to each other, separated by whitespace. `f a` means "apply `f` to `a`".

Application is left associative. `f a b c` means `((f a) b) c`. The first argument is applied first, then the next.

```
f a b c          is   (((f a) b) c)
plus two three   is   ((plus two) three)
```

This is why a function that takes two arguments, like `plus`, can be called with both arguments written side by side.

### 4.5 Parentheses: grouping

Parentheses change how the parser groups tokens. They are needed in these cases:

1. An application used as an argument. Without parentheses, the argument is split off the left:

```
f g x            is   (f g) x     which passes x to the result of f g
f (g x)          is   f applied to the result of g x
```

2. An abstraction used as an argument or inside an application:

```
f (λx. x)        is   f applied to the identity
f λx. x          is   f applied to (λx. x)   ok, but the body is greedy
(f λx. x) y      is   ((f (λx. x)) y)       parentheses limit the body
```

3. A lambda in the middle of a larger expression. The body would swallow everything after it, so write `(λx. x)` to end it.

Parentheses are not needed around a plain name or a single number-like name: `f x` and `f (x)` mean the same thing.

Every `(` needs a matching `)`. A missing one gives `Missing closing ')'`. An extra `)` gives `Unexpected ')'`. The empty pair `()` gives `Empty expression`.

### 4.6 Summary of grouping

| Written | Parsed as | Why |
|---|---|---|
| `f a b` | `((f a) b)` | Application is left associative. |
| `f (a b)` | `f` applied to `(a b)` | Parentheses make the argument one unit. |
| `λx. f x y` | `λx. ((f x) y)` | The body extends to the right. |
| `(λx. f x) y` | `((λx. (f x)) y)` | Parentheses end the body before `y`. |
| `λx. λy. x` | `λx. (λy. x)` | Nested abstractions are curried. |
| `f λx. x y` | `f (λx. (x y))` | Application before `λ` is at the same level. |

### 4.7 Names

A name is any run of characters that contains no whitespace, parentheses, or `λ`, and does not contain a `.` that directly follows a lambda parameter. Examples of valid names: `pair`, `x1`, `hel~o`, `a\b`, `yes?`, `x`.

A dot that is not directly after a lambda parameter is silently dropped by the tokenizer. So `example.com` becomes the two names `example` and `com`, applied to each other. Where a dot is needed in a name (for example in a URL for `fetch`), write `\` or `~` (section 11).

In names used by the fetch and regex primitives, the braille blank `⠀` (U+2800) stands for a space.

### 4.8 Comments

A `//` starts a comment that runs to the end of the line. The comment is removed before the statement is checked.

<a id="en-ast"></a>

## 5. Abstract syntax tree

After parsing, every term is one of three immutable dataclass nodes:

| Node | Fields | Printed form |
|---|---|---|
| `Var(name)` | `name`: a string | `name` |
| `Lambda(param, body)` | `param`: a string, `body`: a node | `(λparam. body)` |
| `Apply(fn, arg)` | `fn`, `arg`: nodes | `(fn arg)` |

For example `λx. x y` becomes `Lambda('x', Apply(Var('x'), Var('y')))`. The string form of that is `(λx. (x y))`.

The AST is the form that is actually evaluated. Parentheses and whitespace only matter during parsing. Two inputs that produce the same tree behave identically: `f a b` and `((f a) b)` are the same node.

<a id="en-statements"></a>

## 6. Statements

The input is split into statements by `_split_statements`:

- `;` separates statements when it is outside parentheses.
- A line break outside parentheses ends a statement. A statement that has an unclosed `(` continues on the next line.
- `//` comments are removed first.

Each statement is one of these forms:

| Form | Meaning |
|---|---|
| `expr` | Evaluates `expr` and prints the formatted result (section 8). |
| `name = expr` | Evaluates `expr` to normal form and stores it under `name`. Prints nothing. |
| `let name = expr` | Same as `name = expr`. The word `let` is removed. |
| `env` | Prints every environment entry as `name:\tvalue`. |
| `import module` | Copies a built-in module's definitions into the environment (section 11). |

Rules that matter:

- A statement is an assignment only if it contains `=` and does not start with `(`. So `(λx. x) = y` is not an assignment and gives a parse error.
- The name before `=` cannot contain spaces, parentheses, dots, or `λ`.
- Assignments are evaluated immediately. `omega = (λx. x x)(λx. x x)` hits the step limit at the moment of the assignment, not later.
- Errors are reported as `Line N: <message>`, where `N` is the line where the statement starts.

Example:

```
// build a number and name it
succ = incr        // alias for the successor
let three = succ two
three             // prints 3
```

<a id="en-evaluation"></a>

## 7. Evaluation

`evaluate(expr, env, max_steps=200000)` runs in three phases.

### 7.1 Environment expansion

Before any reduction, `_expand_env` walks the term and replaces each free name that exists in the environment with its stored value. A name bound by a lambda inside the expression shadows any environment entry with the same name.

The name `coin` is handled specially at this step (section 9).

Expansion does not recurse into stored values. Values in the environment are already in normal form, so they are inserted as is.

### 7.2 Normal order reduction

Reduction works in steps. `reduce_once` finds the leftmost, outermost beta redex and reduces it.

1. Beta reduction: `Apply(Lambda(p, b), a)` becomes `b` with every free `p` replaced by `a`.
2. If the function part of an application can still reduce, reduce it first. Otherwise reduce the argument.
3. The body of a lambda is also reduced, so the final result is a full normal form, not only the head.
4. Primitives (`__fetch`, `__rmatch`, `__ifmatch`) are executed when their arguments are ready (section 11).

Normal order is used so that a term with a normal form is reduced to it even if some arguments would be unused. The engine loops until no step changes the term. If 200000 steps are not enough, it raises `Evaluation limit reached (possible infinite recursion)`.

Each step scans the term, so large computations are slow.

### 7.3 Capture-avoiding substitution

`_substitute(expr, x, r)` replaces `x` with `r` and avoids capturing free variables:

- Inside `λx. ...` the name `x` is shadowed, so nothing is replaced there.
- If a binder `p` in the body is a free variable of `r`, the binder is renamed first. `_fresh_var` tries `p`, then `p1`, `p2`, and so on, until the name is not in the set to avoid.

For example, substituting `y` into `λy. x` is safe, and the binder is renamed to `y1` before the `y` is inserted.

<a id="en-output"></a>

## 8. Output formatting and value representation

This section explains how results are displayed. This is intended and working behavior, not an error.

The reduction engine always produces a normal form, which is a term made of lambdas and applications only. A Church numeral such as `one` is `λf. λx. (f x)`, and a boolean such as `true` is `λt. λf. t`. These are correct normal forms but are hard to read. After reduction, `format_value` recognizes the common shapes of these encodings and prints them as ordinary values. This decoding is applied to the final result only. Internal computation still uses the Church forms.

The main cases:

| You type | Normal form (internal) | Printed |
|---|---|---|
| `zero` | `λf. λx. x` | `0` |
| `one` | `λf. λx. (f x)` | `1` |
| `two` | `λf. λx. (f (f x))` | `2` |
| `plus two three` | `λf. λx. (f (f (f (f (f x)))))` | `5` |
| `true` | `λt. λf. t` | `true` |
| `false` | `λt. λf. f` | `0` (see the note below) |
| `nil` | `λx. λt. λf. t` | `nil` |
| `pair one two` | `λf. ((f one) two)` | `(1, 2)` |
| `first (pair one two)` | `one` | `1` |
| `λx. x` | `(λx. x)` | `(λx. x)` (unrecognized, printed as the term) |

The rules `format_value` applies, in order:

1. `nil` check: a term of the form `λx. λt. λf. t` where the three parameters are distinct is printed as `nil`. The `nil` name in the environment is `λx. true`, which has this shape.
2. Boolean `true`: a term `λt. λf. t` (the outer parameter is returned) is printed as `true`.
3. Church numeral: a term `λf. λx. f (f (... x))` with `n` applications of `f` is printed as the number `n`. The count includes zero, so `λf. λx. x` prints `0`.
4. Pair: a term `λf. ((f a) b)` is printed as `(a, b)`, where `a` and `b` are formatted by the same rules, recursively. So a pair of pairs can print as `((1, 2), 3)`.
5. Anything else is printed as the fully parenthesized term from the AST, for example `(λx. (x y))`.

The result of an assignment is not printed at all. The result of an expression statement is always formatted.

### 8.1 Important note: false and zero print the same

`false` is `λt. λf. f`. The numeral `zero` is `λf. λx. x`. These have the same structure, so the decoder prints both as `0`. The engine recognizes the shape of the term and does not know the meaning you intended. This is a consequence of the chosen encodings and of `format_value`, and it is the designed behavior. To tell them apart, use `iszero` or `if` on the value rather than reading the printed output. For example, `not true` prints `0`, which is the boolean `false`.

### 8.2 Why this is normal

A reduced value is printed in its most readable form. `one` printing as `1` is the same value as `λf. λx. (f x)`, printed in a form people can read. Unrecognized terms such as `(λx. x)` are printed as the term, because that is their normal form and the engine has no shorter name for them.

<a id="en-coin"></a>

## 9. The coin value

`coin` is a special name that represents a random bit. It evaluates to either `zero` (printed `0`) or `one` (printed `1`).

How it works, from `_expand_env`: when a free variable named `coin` appears in an expression and both `zero` and `one` exist in the environment, the engine calls `random.choice` on those two values. Each occurrence of `coin` is chosen separately.

The environment entry for `coin` is set to `zero` in `build_default_env`. That entry is not used for expansion, because the special check runs first. It only means `coin` appears in `env` listings.

Examples:

```
coin                 prints 0 or 1, chosen at random each time
plus coin two        prints 2 or 3 (coin is 0 or 1, added to two)
pair coin coin       prints (0, 0), (0, 1), (1, 0) or (1, 1)
```

With the `pair coin coin` example, the two occurrences are chosen independently, so all four pairs are possible.

Saved values are fixed:

```
c = coin             c is chosen once, at the assignment
plus c two           the same bit is used every time c is used
```

A stored value is not re-expanded, so `c` keeps the bit it received when it was assigned. The same holds for any environment entry. Inside a bot custom command, the body is re-evaluated on each call, so a `coin` in the body is random on each call.

`coin` is not prompted for as an unbound name (section 12). It cannot be overwritten by an assignment in the same expression without going through the environment.

<a id="en-church"></a>

## 10. Church environment (DEFAULT_ENV_SOURCE)

`build_default_env()` evaluates the entries of `DEFAULT_ENV_SOURCE` in order, so later entries can refer to earlier ones. `coin` is set after the list is evaluated, as described in section 9.

### 10.1 Booleans

| Name | Definition | Printed |
|---|---|---|
| `true` | `λt. λf. t` | `true` |
| `false` | `λt. λf. f` | `0` (section 8.1) |
| `and` | `λa. λb. ((a b) a)` | |
| `or` | `λa. λb. ((a a) b)` | |
| `not` | `λb. ((b false) true)` | |
| `if` | `λp. λa. λb. ((p a) b)` | |

Examples: `and true false` prints `0`. `or false true` prints `true`. `if true one two` prints `1`.

### 10.2 Pairs and lists

| Name | Definition | Notes |
|---|---|---|
| `pair`, `cons` | `λx. λy. λf. ((f x) y)` | identical |
| `first`, `car` | `λp. (p true)` | identical |
| `second`, `cdr` | `λp. (p false)` | identical |
| `nil`, `empty` | `λx. true` | identical; prints `nil` |
| `null`, `isempty` | `λp. (p (λx. λy. false))` | identical; `null nil` prints `true` |
| `tree` | `λd. λl. λr. ((pair d) ((pair l) r))` | |
| `datum`, `left`, `right` | `first t`, `first (second t)`, `second (second t)` | |

The list encoding is built from pairs. `cons` builds a pair, `nil` marks the end, and `null` checks for it.

### 10.3 Combinators

| Name | Definition |
|---|---|
| `I` | `λx. x` |
| `K` | `λx. λy. x` |
| `S` | `λx. λy. λz. ((x z) (y z))` |
| `B` | `λx. λy. λz. (x (y z))` |
| `C` | `λx. λy. λz. ((x z) y)` |
| `W` | `λx. λy. ((x y) y)` |

### 10.4 Church numerals

| Name | Definition | Printed |
|---|---|---|
| `zero` | `λf. λx. x` | `0` |
| `one` to `ten` | `λf. λx. f^n x` | `1` to `10` |
| `incr` | `λn. λf. λy. (f ((n f) y))` | successor |
| `plus` | `λm. λn. ((m incr) n)` | addition |
| `times` | `λm. λn. ((m (plus n)) zero)` | multiplication |
| `iszero` | `λn. ((n (λy. false)) true)` | returns `true` for zero |
| `pred` | `λn. λf. λx. (((n (λg. λh. (h (g f)))) (λu. x)) (λu. u))` | predecessor, `pred zero` is `zero` |
| `sub` | `λm. λn. ((n pred) m)` | truncated subtraction: `sub two five` prints `0` |
| `numeq` | `λm. λn. ((and (iszero ((sub m) n))) (iszero ((sub n) m)))` | equality test |

There are no negative numbers, no division, and no real numbers.

### 10.5 Fibonacci

| Name | Definition |
|---|---|
| `fibstep` | `λp. ((pair (second p)) ((plus (first p)) (second p)))` |
| `fib` | `λn. (first ((n fibstep) ((pair zero) one)))` |

`fib n` returns the n-th Fibonacci number, with F(0) = 0 and F(1) = 1. It applies `fibstep` n times to the pair (0, 1).

### 10.6 Peano and bijective encodings

The default environment contains no Peano-style types and no bijective base-2 encoding. Numbers are Church numerals only.

<a id="en-primitives"></a>

## 11. Built-in modules and primitives

### 11.1 Modules

`import name` copies a module's definitions into the environment.

| Module | Definitions | Wrapper |
|---|---|---|
| `fetch` | `fetch` | `λu. (__fetch u)` |
| `fetcher` | `fetch` | same as `fetch` |
| `re` | `__rmatch`, `__ifmatch` | see 11.3 and 11.4 |

An unknown name gives `Unknown module '<name>'`.

### 11.2 fetch

`fetch` requests a web page. Its argument is reduced first, then `_exec_fetch` runs:

1. The text is turned into a URL. `⠀` becomes a space, `\` becomes `.`, and `~` becomes `=`. Spaces are trimmed.
2. If there is no `http://` or `https://` prefix, `https://` is added.
3. Query parameters after `?` are re-encoded.
4. The request uses a `Mozilla/5.0` user agent and an 8 second timeout.
5. `_to_plain_markdown` removes `script`, `style` and `noscript` blocks, turns `<br>` and block tags into newlines, strips other tags, unescapes HTML, collapses spaces, and drops empty lines. The result is cut to 3000 characters.
6. The result is returned as one name, with spaces replaced by `⠀` and newlines kept as `⠀\n`.

Any failure raises `fetch failed: <reason>`.

Example: after `import fetch`, `fetch example\com` requests `https://example.com`.

### 11.3 rmatch

`rmatch s p` searches string `s` for the regular expression `p` using Python `re.search`.

- If there is a match, the result is the matched text.
- If there is no match, the result is `nil`.

Pattern encoding (`_decode_regex`):

- `~` becomes `.`, which matches any character.
- `||` becomes `|`, which is regex alternation.
- A single `|` is not alternation. It is replaced alternately with `(` and `)`, so `a|b` becomes `a(b`, which is invalid. Use `||`.
- `(`, `)` and `.` cannot be written directly, because the tokenizer removes or splits on them. Groups and literal dots are not available.
- `⠀` becomes a space in both the subject and the pattern.

An invalid pattern raises `Invalid regex '<pattern>': ...`.

### 11.4 ifmatch

`__ifmatch s p` returns the Church boolean `true` if the pattern matches `s`, and `false` otherwise. It uses the same pattern encoding as `__rmatch`. Use `if (__ifmatch s p) a b` to choose between two branches.

### 11.5 Safety

Primitives run on the host machine. `fetch` can request any URL the host can reach. It has no allow list and no authentication, so do not expose it to untrusted users without restriction.

<a id="en-input"></a>

## 12. Types of inputs

An input is a name that the engine asks the user for while a statement is running. The bot replies `<name> = ?`, and the user's next message is the value for that name.

The rules come from two functions in `module.py`.

`_unbound_vars(expr, env, bound=set())` scans an expression for free variables. For each name it sets:

- `is_single_letter = len(expr.name) == 1 and expr.name.isalpha()`
- `is_question = expr.name.endswith("?")`

A name is treated as an interactive input only if all of these hold:

- it is not in `bound` (it is not bound by a lambda in the same expression);
- it is not in `env` (it is not already defined);
- `is_single_letter` or `is_question` is true.

`run_source(source, env=None, on_input=None)` calls `_unbound_vars` before it evaluates each statement. For each name it returned:

1. If the name is not in `env`, it calls `raw_val = on_input(var_name)`, which prompts the user.
2. It parses and normalizes `raw_val`, evaluates the result with `env`, and stores the result in `env[var_name]`.

A free name that satisfies neither rule is not prompted. It stays an ordinary free variable in the expression.

### 12.1 Question suffix inputs

A name that ends with `?` is always a prompt input, regardless of its length. Examples: `x?`, `prompt?`, `name?`.

```
plus x? two          bot asks: x? = ?
3                    reply, then prints 5
```

The `?` is part of the name. The name `x?` is stored under `x?`, not `x`, so `x` is still undefined afterwards.

Because the rule only checks the last character, a name that is only `?` also satisfies it. Such a name is prompted as `? = ?`.

### 12.2 Single-letter inputs

A name of exactly one character that passes `str.isalpha()` is a prompt input. Examples: `a`, `b`, `x`.

`isalpha()` accepts any Unicode letter, not only ASCII. So a single Cyrillic letter such as `а` is also prompted.

```
plus a two           bot asks: a = ?
three                reply, then prints 5
```

A single digit or symbol is not prompted. Digits and punctuation fail `isalpha()`.

### 12.3 Undefined variables

A free name that is longer than one character and does not end with `?` is not prompted. It is an undefined variable. The engine treats it as follows:

- Parsing: the tokenizer creates a `Var` node for it, the same as any other name. Parsing does not check whether the name is defined.
- Environment lookup: `_expand_env` replaces a name only if it exists in `env`. Otherwise the `Var` is left as it is.
- Evaluation: the free `Var` is not a function and cannot be reduced, so it stays in the result as a symbol. It is printed by name.

Examples:

```
foo                  prints foo
plus foo two         prints a term that still contains foo, not a number
```

In `plus foo two`, `plus` is defined in `env`, so it is expanded. `foo` is not defined and is not prompted, so it remains in the result as a symbol. The final output is an unevaluated term containing `foo`.

A name that is defined in `env` is never prompted, even if it is one letter. A name bound by a lambda in the same expression is never prompted either:

```
λa. plus a two      a is bound by the lambda, so no prompt is shown
```

If you want a longer name to be asked for, end it with `?` (section 12.1) or define it with an assignment first.

<a id="en-bot"></a>

## 13. VK bot commands in start.py

The VK bot uses the same engine. Its rules are:

- Only human users (positive user id) can use the bot. Bots are ignored.
- A message is treated as lambda code if its first statement parses, and it starts with `env`, `coin`, `import `, or contains `(`, `)`, `λ`, `=`, or `;`.
- A message that starts with `/` is a bot command, not lambda code.
- Results are joined with new lines. If the input was normalized and has no `;`, the reply shows the normalized form, an arrow `→`, and the result.
- Errors are returned as `Error: <message>`.
- When the engine asks for an input, the bot replies `<name> = ?` (section 12). A pending request is cleared after success or error.

### 13.1 /newenv

Creates a custom command that lasts for a set number of hours.

Syntax:

```
/newenv <name> = <statement1>; <statement2>; ...
/newenv <name> nil
```

Steps:

1. Send `/newenv double = λn. plus n n`.
2. The bot asks: `⏳ How many hours should double live? (1–24)`.
3. Reply with a whole number from 1 to 24. The confirmation is `✅ Saved double for <N>h (in this subcommunity)` or `(in your DM)`.

Rules:

- The name may start with `/`. The stored name is the typed name in lowercase. Saving `/double` means you call it as `/double`. Saving `double` means you call it as `double`.
- The name must be ASCII letters or digits, after an optional `/`. Otherwise the reply is `Error: Command name must be letters/digits (with optional leading '/').`
- Each statement is parsed when saved. A parse error returns `Error in expression: <message>`. `import <module>` is accepted only for names in `BUILTIN_MODULES`.
- Hours must be a whole number from 1 to 24. Other input returns `Please enter a whole number of hours from 1 to 24.`, and out-of-range numbers return `Hours must be between 1 and 24.`
- `/newenv <name> nil` deletes the command immediately and replies `🗑️ Deleted <name>.`
- Storage is in memory only. Each entry expires after its hours. It is stored per chat for group chats, and per DM for private chats.

Calling a command: `<name> <argument>` applies the stored body to the argument. The argument is appended to the last statement. If that statement is `name = expr`, the argument is applied to `expr`.

<a id="en-limits"></a>

## 14. Limitations and known issues

### Language

- No division, negative numbers, real numbers, or string values beyond names.
- Numerals are Church numerals only. `sub` truncates at zero.
- `false` and `zero` both print as `0` (section 8.1).
- Dots outside a lambda parameter are dropped, so `a.b` is read as `a b`.
- A plain backslash is not a lambda. Only `\lambda`, `λ`, `Λ` and `𝜆` are.
- `λxy.` is one parameter named `xy`. Multi-parameter shorthand is not supported.
- A dot must come directly after the parameter (`λx.`), not after a space.
- Normal order reduces under binders and reduces unused arguments too. Terms that have a normal form may still be slow, and non-terminating terms stop at 200000 steps.
- Each step scans the whole term, so large computations are slow.
- Assignments are evaluated immediately.
- Multi-character undefined names are not prompted (section 12.3).
- Expressions deeper than the recursion limit (set to 20000 in `module.py`) raise `RecursionError`, which is not a `LambdaCalculusError`.

### Regex and fetch

- A single `|` is not alternation (section 11.3). Use `||`.
- Patterns cannot contain groups or a literal dot.
- `fetch` has no allow list and no authentication. Output is capped at 3000 characters.

### Bot

- All state is in memory. A restart clears custom commands, pending assignments, and pending inputs.
- The bot's `_looks_like_lambda` check decides whether a message is code. Ordinary sentences that contain `(` or `=` may be treated as code.

<a id="en-examples"></a>

## 15. Examples

The outputs below were derived by reading `module.py`. They have not been executed in this review. Verify them in the bot before relying on them.

Arithmetic:

```
plus two three        prints 5
times two three       prints 6
pred five             prints 4
sub two five          prints 0
fib ten               prints 55
```

Booleans:

```
iszero zero           prints true
not true              prints 0       (the boolean false)
numeq two two         prints true
```

Pairs:

```
first (pair one two)  prints 1
pair one two          prints (1, 2)
```

An assignment:

```
double = λn. plus n n
double three          prints 6
```

Free name prompt (the bot asks `a = ?`):

```
plus a two            bot asks: a = ?
three                 reply, then prints 5
```

Coin:

```
coin                  prints 0 or 1, at random
plus coin two         prints 2 or 3, at random
```

Regex:

```
rmatch hello hel~o    prints hello
rmatch hello xyz      prints nil
if (__ifmatch hello h~llo) yes no    prints yes
if (__ifmatch cat dog||cat) found missing    prints found
```

Bot custom command, in a DM for 2 hours:

```
/newenv double = λn. plus n n
```

Reply `2` when asked for hours. Then send `double two`, which prints 4. Delete it with `/newenv double nil`.


<a id="en-regex"></a>

## 16. Regex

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

<a id="en-delays"></a>

## 17. Delays and Bounded Recursion

This guide explains how to delay a computation in lambda calculus, how to force it, and how Church numerals drive bounded iteration (for example `fib`). The bot's own source (`main.py`, `handlers/start.py`) contains no recursion or delay primitives. Everything here is lambda calculus, evaluated by the engine.

### 1. Wrapping a computation (thunk)

An expression is delayed by putting it behind an abstraction whose parameter is not used:

```
λd. expr
```

The body `expr` is not needed until someone applies the function. The shape `λd. ...` is a thunk.

The engine uses normal order reduction and reduces under binders, so the body of a lambda is also reduced. A thunk does not stop reduction inside its body. It only controls when the body is substituted into a larger context. Example: `λd. omega` where `omega` loops forever will still be reduced when the engine normalizes the term, so avoid thunks around non-terminating code.

### 2. Forcing a thunk

Forcing means applying the thunk to an argument. The usual argument is `I` (`λx. x`), since it returns whatever it is given:

```
(λd. plus two three) I        // forces the thunk, gives 5
```

The argument is ignored by `λd.`, so any value works. `I` is a convention.

### 3. Conditional branch delay

When only one branch of a conditional should run, wrap both branches and force the chosen one:

```
(if true (λd. one) (λd. two)) I        // gives 1
(if false (λd. one) (λd. two)) I       // gives 2
```

`if` selects a function. Only that function is applied to `I`, so the unselected branch is never forced. Without the wrapping, both branches are arguments, and both would be normalized before the choice (see the note in section 1).

### 4. Church numerals as repeaters

A Church numeral `n` applies a function `n` times:

```
n f x = f (f ... (f x))   // n applications of f
```

The numeral is itself a loop of bounded length. Applying `three step init` runs `step` exactly three times. There is no infinite loop because the count is fixed when the numeral is built.

### 5. Example: Fibonacci without a fixed-point combinator

The default environment defines:

```
fibstep = λp. ((pair (second p)) ((plus (first p)) (second p)))
fib     = λn. (first ((n fibstep) ((pair zero) one)))
```

The state is a pair `(a, b)`, starting at `(0, 1)`. Each `fibstep` maps `(a, b)` to `(b, a + b)`. Applying `fibstep` `n` times gives `(F(n), F(n+1))`, and `first` extracts `F(n)`.

```
fib zero     // 0
fib one      // 1
fib five     // 5
```

No recursion is needed. The number of steps is the numeral `n`, which is what makes the iteration bounded.

### 6. Choosing between evaluation and delay

- Use a plain argument when the value is cheap and always needed.
- Use a thunk `λd. expr` when the value is only sometimes needed (for example one branch of a conditional).
- Use a Church numeral with a step function when you need a fixed number of repetitions.

### 7. Creating Delays (Church-Numeral Step Burning)

Because pure Lambda Calculus has no built-in sleep() or system clock, VKLambda creates delays by burning β-reduction steps using Church numerals before returning a value.

How It Works:

A Church numeral N applies a function f to an argument x exactly N times:

```
N f x = f(f(...f(x)...))   (N times)
```

When you pass the identity function (λx. x) (or I) as f and your target expression as x, the evaluator performs N β-reduction steps before returning your value unchanged:

```
(((ten two) (λx. x)) Hello!)
```

Controlling Delay Duration with Church Exponentiation:

In Church encoding, applying one Church numeral to another computes exponentiation (B^A):

- `(two ten)` -> 10^2 = 100 reduction steps (tiny pause)
- `(ten two)` -> 2^10 = 1,024 reduction steps (~0.5–1 second pause)
- `(four (two four))` -> (2^4)^4 = 16^4 = 65,536 reduction steps (~1–2 second pause)

Reusable wait Helper:

```
wait = (λn. (λv. ((n I) v)));
((wait (four (two four))) Ready!)
```

Important Safeguard (max_steps = 200,000):

VKLambda's evaluate() loop enforces a max_steps=200000 limit to prevent infinite loops from freezing the bot. Keep delay exponents below 200,000 steps (such as `(four (two four))` = 65,536) so the delay completes cleanly without triggering "Evaluation limit reached".

<a id="en-math"></a>

## 18. Math and Conditionals

This guide covers Church numerals, arithmetic macros, Church exponentiation, Church booleans, `if`, and how results are printed by `format_value`. Macro definitions are from `DEFAULT_ENV_SOURCE`.

### 1. Church numerals

A numeral `n` is a function that applies `f` to `x` exactly `n` times:

```
zero  = λf. λx. x
one   = λf. λx. (f x)
two   = λf. λx. (f (f x))
three = λf. λx. (f (f (f x)))
```

`zero` through `ten` are defined this way. The printer shows the count, so `two` prints `2`.

### 2. Successor and addition

```
incr = λn. λf. λx. f (n f x)
plus = λm. λn. ((m incr) n)
```

`incr` adds one application of `f`. `plus m n` applies `incr` `m` times to `n`.

Step by step, `plus two three`:

```
((two incr) three)
= (incr (incr three))
= (incr four)
= five
```

Prints `5`.

### 3. Multiplication

```
times = λm. λn. ((m (plus n)) zero)
```

`times m n` adds `n` to zero, `m` times. Example: `times two three` gives `six`. Prints `6`.

### 4. Church exponentiation

In Church numerals, `m^n` is the exponent applied to the base: `n m`.

```
(n m)   // base m applied n times to ...
```

Example: `two three` is 3^2 = 9. To see the value, apply it to `incr` and `zero`. `three incr` adds 3, and applying that function three times adds 9 in total:

```
((two three) incr) zero  // 9
```

### 5. Predecessor and subtraction

```
pred = λn. λf. λx. (((n (λg. λh. (h (g f)))) (λu. x)) (λu. u))
sub  = λm. λn. ((n pred) m)
```

`pred zero` stays `zero`. `sub m n` is truncated subtraction, so `sub two five` prints `0`.

### 6. Zero test and equality

```
iszero = λn. ((n (λy. false)) true)
numeq  = λm. λn. ((and (iszero ((sub m) n))) (iszero ((sub n) m)))
```

`iszero` returns `true` for zero, `false` otherwise. `numeq m n` is `true` when `m` and `n` are equal.

### 7. Church booleans

```
true  = λx. λy. x
false = λx. λy. y
```

`true` picks the first argument. `false` picks the second. They are used by `if`:

```
if = λp. λa. λb. ((p a) b)
```

```
if true one two     // 1
if false one two    // 2
```

### 8. Logic macros

```
and = λa. λb. ((a b) a)
or  = λa. λb. ((a a) b)
not = λb. ((b false) true)
```

Examples: `and true false` is `false`, which prints `0`. `or false true` is `true`, which prints `true`.

### 9. How results are printed (`format_value`)

The engine reduces to normal form and then `format_value` recognizes the shape:

- `λf. λx. x` prints `0`, and so does `false` (see the warning below).
- `λf. λx. f (f ... x)` with `n` applications of `f` prints `n`.
- `λt. λf. t` prints `true`.
- `λx. λt. λf. t` prints `nil`.
- `λf. ((f a) b)` prints `(a, b)`, with each part formatted recursively.
- Anything else prints as the normal form term.

Warning: `false` and `zero` have the same shape (the second parameter is returned), so they print the same (`0`). Use `iszero` or `if` to test a value, not the printed output. For example, `not true` prints `0`, which is the boolean `false`.

### 10. Checking results

```
plus two three       // 5
times two three      // 6
sub five two         // 3
sub two five         // 0
if (iszero zero) yes no
```

<a id="en-multi"></a>

## 19. Multiple inputs and /newenv

### 1. What counts as an input

An input is a free name in your expression that is not defined yet. When the engine reaches it, evaluation pauses and the bot asks you in chat. Your next message is the value, and evaluation continues.

A free name prompts you when either of these is true:

- **Question-phrase variable.** The name ends with `?`. The bot sends that exact text as the prompt message. Write spaces as the braille blank `⠀` (U+2800), so the whole question stays one token. Do not put `(` or `)` inside the question. Use square brackets instead, such as `[a/b]`, so the parser does not split the token.
- **Single-letter variable.** The name is one ASCII letter, such as `x`, `y` or `z`. The bot asks `x = ?`.

Any other free name is not prompted. It stays a free variable. A name is also not prompted if it is already defined in the environment, or if a lambda in the same expression binds it.

### 2. Question prompts with the braille blank

Use `⠀` instead of regular spaces inside a question, and avoid parentheses inside it:

```
name = What's⠀your⠀name?;
((pair Hello,) name)
```

The bot sends `What's your name?` as the prompt. Your reply is stored under `name?`, and the second statement prints a pair built from `Hello,` and your reply.

To prompt for something with options, use square brackets:

```
q = Pick⠀one⠀[a/b]?;
q
```

### 3. Single-letter inputs

```
plus x y
```

The bot asks `x = ?`, then `y = ?`. The result is the sum. Only ASCII letters count. A single Cyrillic letter such as `а` is not prompted, so write a name like `x?` instead.

### 4. How your reply is parsed

What you type as a reply is read in one of three ways:

- **Lambda expression.** If your reply contains parentheses, `λ`, `\lambda`, `Λ` or `𝜆`, the engine evaluates it as code. For example `(plus two three)` or `\lambda x. x`.
- **Built-in name.** If your reply is the name of an environment value, such as `four`, `true` or `zero`, the input is bound to that built-in value.
- **Plain word or phrase.** Any other reply, such as `Sveta` or `New York`, is converted to a single `⠀`-joined token and bound as a value. `New York` becomes `New⠀York`, so the parser does not crash on the space.

### 5. Sequential prompting

Inputs are asked in the order they appear in the expression, one per reply. You must answer each prompt before the statement runs. A message that starts with `/` is treated as a command, not an answer, so the prompt stays open.

### 6. Combining inputs in a single statement

You can put both inputs in one expression, or split them across statements using a name:

```
total = plus x? y?
total
```

The first line asks for `x?` and `y?`, then stores the result in `total`. The second line prints it.

Inputs are not kept between separate messages, except through a named result. A stored value only exists in the chat that asked for it, and an answer is only used for the statement that requested it.

### 7. Making a two-input program

Write a lambda that takes both values, then apply it to the inputs:

```
add2 = λa. λb. plus a b
add2 x? y?
```

The parameters `a` and `b` are bound by the lambda, so they are not prompted. `x?` and `y?` are prompted.

### 8. Regex checks with ifmatch in a quiz

`ifmatch haystack pattern true-branch false-branch` returns the first branch if the pattern matches the haystack, and the second branch otherwise. The pattern is written between `|` delimiters. Each `|` becomes a parenthesis, so `|?i|^is$` is read as `(?i)^is$`, which is a case-insensitive match for `is`.

The following quiz is a complete `/newenv` command. It asks two questions with square-bracket options and scores the answers:

```
/newenv /a1quiz =
  import re;
  q1 = 1-⠀She⠀___⠀from⠀Russia⠀[am/is/are]?;
  s1 = ifmatch q1 |?i|^is$ one zero;
  q2 = 2-⠀___⠀you⠀like⠀coffee⠀[Do/Does]?;
  s2 = ifmatch q2 |?i|^do$ one zero;
  total = plus s1 s2;
  if (numeq total two) Perfect⠀2/2! ((pair Score:) total)
```

The pattern `|?i|^is$` matches a reply that is `is`, `Is` or `IS`. The `^` and `$` anchors make it match only the whole answer, so `is not` does not match.

### 9. Defining a reusable command with /newenv

`/newenv` stores a command for one chat (a subcommunity chat or your own DM). Syntax:

```
/newenv <name> = <stmt1>; <stmt2>; ...
```

The name can start with `/`, which is removed. It must contain only ASCII letters and digits. Statements are separated by `;`. `import <module>` is allowed for built-in modules.

After a valid command, the bot asks:

```
⏳ How many hours should <name> live? (1–24)
```

Reply with a whole number from 1 to 24. The command is saved and expires after that many hours.

Example:

```
/newenv /double = λx. plus x x
6                     // reply to the hours question
/double 3             // prints 6
```

Calling: send the command name, followed by an optional argument. With an argument, the bot applies the last statement to it. For `name = rhs`, it runs `name = (rhs arg)` and then prints `name`. Otherwise it runs `(last arg)`.

Input prompts work inside commands too. If a command's body uses a question-phrase or single-letter name, the bot asks for it when the command is called.

Deleting: `/newenv <name> = nil` removes the command in the current chat.

Notes:

- Commands are per chat. A command defined in one chat is not visible in another.
- Commands are only checked for syntax when defined. Runtime errors appear when the command is called.
- Commands are re-evaluated on each call, so a `coin` in the body is random each time.
- Expired commands are removed on the next lookup.

[Back to top](#top)

---

<a id="russian"></a>

# Русский

[English version ↑](#english)

<a id="ru-toc"></a>

## Оглавление

1. [Обзор](#ru-overview)
2. [Структура репозитория](#ru-layout)
3. [Модуль интерпретатора](#ru-module)
4. [Синтаксис](#ru-syntax)
5. [Абстрактное синтаксическое дерево](#ru-ast)
6. [Инструкции](#ru-statements)
7. [Вычисление](#ru-evaluation)
8. [Форматирование вывода и представление значений](#ru-output)
9. [Значение coin](#ru-coin)
10. [Церковное окружение (DEFAULT_ENV_SOURCE)](#ru-church)
11. [Встроенные модули и примитивы](#ru-primitives)
12. [Типы входных данных](#ru-input)
13. [Команды бота ВКонтакте в start.py](#ru-bot)
14. [Ограничения и известные проблемы](#ru-limits)
15. [Примеры](#ru-examples)
16. [Регулярные выражения](#ru-regex)
17. [Задержки и ограниченная рекурсия](#ru-delays)
18. [Арифметика и условия](#ru-math)
19. [Несколько входных данных и /newenv](#ru-multi)

<a id="ru-overview"></a>

## 1. Обзор

Vklambda это движок чистого нетипизированного лямбда-исчисления на Python. Он разбирает лямбда-терм, редуцирует его по нормальному порядку и выводит результат в читаемом виде. В движке нет понятия типов, и каждое значение является функцией.

Движок используется ботом сообщества ВКонтакте (на библиотеке vkbottle). Пользователи пишут в чат выражения или инструкции лямбда-исчисления, а бот отвечает результатом. Бот добавляет пользовательские команды для каждого чата (`/newenv`).

<a id="ru-layout"></a>

## 2. Структура репозитория

- `MyTool/main.py`: точка входа бота. Импортирует `config` (не закоммичен), регистрирует обработчики из `handlers/start.py`, `handlers/echo.py`, `handlers/states.py`, `handlers/states2.py` и `keyboards/project.py`, затем запускает опрос.
- `MyTool/handlers/start.py`: вся логика лямбда-кода в чате. Добавляет `~/Desktop/Lambda Calculus` в `sys.path` и импортирует `module`.
- `MyTool/apex.py`: отдельный небольшой бот vkbottle (приветствие, кубик, пароль, подсчёт слов). Движок он не использует.
- `MyTool/bot_text.py`: статические строки ответов.
- `MyTool/keyboards/`, `MyTool/handlers/states*.py`, `MyTool/utils/logger.py`: вспомогательные модули бота.
- `bot.xcodeproj/`: папка проекта Xcode.

Файл движка `module.py` в этом репозитории не хранится. Его нужно положить в папку `Lambda Calculus` на машине.

<a id="ru-module"></a>

## 3. Модуль интерпретатора

Вся логика движка находится в `module.py`. Бот использует публичные имена: `parse`, `evaluate`, `run_source`, `normalize_lambda`, `build_default_env`, `format_value`, `BUILTIN_MODULES`, `LambdaCalculusError`.

Основные внутренние части:

| Часть | Назначение |
|---|---|
| `tokenize` | Разбивает текст на токены: `λ`, `(`, `)`, `.` и имена. |
| `parse` / `parse_expr` | Строит AST из токенов. |
| `Var`, `Lambda`, `Apply` | Три типа узлов AST (раздел 5). |
| `_expand_env` | Заменяет свободные имена значениями окружения и обрабатывает `coin` (разделы 7 и 9). |
| `evaluate` / `reduce_once` | Редукция по нормальному порядку, по одному шагу. |
| `_substitute`, `_fresh_var`, `_free_vars` | Подстановка без захвата переменных. |
| `_unbound_vars` | Находит свободные имена, которые нужно запросить как входные данные (раздел 12). |
| `format_value` | Превращает редуцированный терм в читаемое значение (раздел 8). |
| `DEFAULT_ENV_SOURCE`, `build_default_env` | Библиотека кодировок Чёрча (раздел 10). |
| `BUILTIN_MODULES`, `_exec_fetch`, `_exec_rmatch`, `_exec_ifmatch` | Необязательные модули и примитивы (раздел 11). |
| `run_source` | Делит ввод на инструкции, запрашивает входные данные и выполняет их (разделы 6 и 12). |

<a id="ru-syntax"></a>

## 4. Синтаксис

В этом разделе объясняется, как текст превращается в терм. Правила соответствуют `tokenize` и `parse_expr`.

### 4.1 Что такое абстракция

Абстракция (её также называют лямбдой или функцией) записывается как `λx. тело`. Это означает: «функция, которая принимает один аргумент, называет его `x` и возвращает `тело`, где каждое вхождение `x` заменяется аргументом при применении».

- `x` это параметр. Это имя, которое обозначает аргумент.
- `тело` это выражение, которое может использовать `x`.
- `λ` вводит параметр. Точка `.` отделяет параметр от тела.

Например, `λx. x` это тождественная функция. Применённая к `y`, она даёт `y`. `λx. λy. x` это функция, которая принимает `x` и возвращает другую функцию. Внутренняя функция игнорирует свой аргумент и всегда возвращает первый `x`.

Символ лямбды можно набрать как `λ`, `\lambda`, `Λ` или `𝜆`. `normalize_lambda` заменяет все эти варианты на `λ` до разбора. Обычная обратная косая черта лямбдой не является: `\x. x` читается как имя `\x`, затем точка, которая отбрасывается, затем `x`. Используйте `λx. x` или `\lambda x. x`.

### 4.2 Параметр

Параметр это один токен, который стоит сразу после `λ`. Токены разделяются пробелами, скобками, а также символами `λ` и `.`.

- В `λx. x` параметр `x`.
- `λxy. x` имеет один параметр с именем `xy`. Это не два параметра. Сокращённая запись `λx y. x` не поддерживается и даёт ошибку `Expected '.' after λx`.
- Вместо неё пишите вложенные абстракции: `λx. λy. x`.
- Между `λ` и параметром может стоять пробел: `λ x. x` работает.
- Точка должна стоять сразу после параметра. `λx. x` работает. `λx .x` не работает: пробел делает точку отбрасываемым символом, и парсер не видит точку после `x`.

### 4.3 Тело: до какого места оно тянется

Тело абстракции тянется вправо как можно дальше. Оно заканчивается только на непарной `)` или в конце инструкции.

```
λx. x y          это   λx. (x y)            тело это применение x к y
λx. f x λy. y   это   λx. (f x (λy. y))   тело включает всё, что справа
(λx. x) y        это   ((λx. x) y)           скобки раньше заканчивают тело
```

Поскольку тело «жадное», `λx. f x` это не `(λx. f) x`. Если нужно, чтобы лямбда закончилась до следующего аргумента, оберните её в скобки.

### 4.4 Применение: что означает пробел

Применение записывается размещением двух выражений рядом, через пробел. `f a` означает «применить `f` к `a`».

Применение левоассоциативно. `f a b c` означает `((f a) b) c`. Сначала применяется первый аргумент, затем следующий.

```
f a b c          это   (((f a) b) c)
plus two three   это   ((plus two) three)
```

Поэтому функция с двумя аргументами, например `plus`, вызывается с обоими аргументами, записанными рядом.

### 4.5 Скобки: группировка

Скобки меняют способ, которым парсер группирует токены. Они нужны в таких случаях:

1. Применение, которое используется как аргумент. Без скобок аргумент отделяется слева:

```
f g x            это   (f g) x     то есть результат f g получает x
f (g x)          это   f, применённая к результату g x
```

2. Абстракция, которая используется как аргумент или внутри применения:

```
f (λx. x)        это   f, применённая к тождественной функции
f λx. x          это   f, применённая к (λx. x)   допустимо, но тело жадное
(f λx. x) y      это   ((f (λx. x)) y)           скобки ограничивают тело
```

3. Лямбда в середине большего выражения. Тело поглотило бы всё, что идёт дальше, поэтому запишите `(λx. x)`, чтобы её закончить.

Скобки вокруг простого имени не нужны: `f x` и `f (x)` означают одно и то же.

Каждая `(` нужна с парной `)`. Отсутствующая даёт `Missing closing ')'`. Лишняя `)` даёт `Unexpected ')'`. Пара скобок `()` без содержимого даёт `Empty expression`.

### 4.6 Сводка по группировке

| Записано | Разобрано как | Почему |
|---|---|---|
| `f a b` | `((f a) b)` | Применение левоассоциативно. |
| `f (a b)` | `f`, применённая к `(a b)` | Скобки делают аргумент единым целым. |
| `λx. f x y` | `λx. ((f x) y)` | Тело тянется вправо. |
| `(λx. f x) y` | `((λx. (f x)) y)` | Скобки заканчивают тело до `y`. |
| `λx. λy. x` | `λx. (λy. x)` | Вложенные абстракции каррированы. |
| `f λx. x y` | `f (λx. (x y))` | Применение до `λ` стоит на том же уровне. |

### 4.7 Имена

Имя это любая последовательность символов, которая не содержит пробелов, скобок и `λ` и не содержит точку, стоящую сразу после параметра лямбды. Примеры допустимых имён: `pair`, `x1`, `hel~o`, `a\b`, `yes?`, `x`.

Точка, которая не стоит сразу после параметра лямбды, молча отбрасывается токенизатором. Поэтому `example.com` становится двумя именами `example` и `com`, применёнными друг к другу. Там, где в имени нужна точка (например, в URL для `fetch`), пишите `\` или `~` (раздел 11).

В именах, которые используют примитивы fetch и регулярных выражений, пустой знак Брайля `⠀` (U+2800) обозначает пробел.

### 4.8 Комментарии

`//` начинает комментарий до конца строки. Комментарий удаляется до проверки инструкции.

<a id="ru-ast"></a>

## 5. Абстрактное синтаксическое дерево

После разбора каждый терм является одним из трёх неизменяемых узлов dataclass:

| Узел | Поля | Строковый вид |
|---|---|---|
| `Var(name)` | `name`: строка | `name` |
| `Lambda(param, body)` | `param`: строка, `body`: узел | `(λparam. body)` |
| `Apply(fn, arg)` | `fn`, `arg`: узлы | `(fn arg)` |

Например, `λx. x y` становится `Lambda('x', Apply(Var('x'), Var('y')))`. Строковый вид этого дерева: `(λx. (x y))`.

AST это форма, которая реально вычисляется. Скобки и пробелы важны только при разборе. Два ввода, которые дают одно дерево, ведут себя одинаково: `f a b` и `((f a) b)` это один и тот же узел.

<a id="ru-statements"></a>

## 6. Инструкции

Ввод делится на инструкции функцией `_split_statements`:

- `;` разделяет инструкции, если находится вне скобок.
- Перевод строки вне скобок завершает инструкцию. Инструкция с незакрытой `(` продолжается на следующей строке.
- Комментарии `//` удаляются первыми.

Каждая инструкция имеет один из видов:

| Вид | Значение |
|---|---|
| `выражение` | Вычисляет выражение и печатает отформатированный результат (раздел 8). |
| `имя = выражение` | Вычисляет выражение до нормальной формы и сохраняет под `имя`. Ничего не печатает. |
| `let имя = выражение` | То же, что `имя = выражение`. Слово `let` убирается. |
| `env` | Печатает все записи окружения в виде `имя:\tзначение`. |
| `import модуль` | Копирует определения встроенного модуля в окружение (раздел 11). |

Правила, которые важны:

- Инструкция является присваиванием, только если содержит `=` и не начинается с `(`. Поэтому `(λx. x) = y` не присваивание и даёт ошибку разбора.
- Имя перед `=` не может содержать пробелы, скобки, точки и `λ`.
- Присваивания вычисляются сразу. `omega = (λx. x x)(λx. x x)` достигает лимита шагов в момент присваивания, а не позже.
- Ошибки выводятся как `Line N: <сообщение>`, где `N` это строка начала инструкции.

Пример:

```
// строим число и даём ему имя
succ = incr        // синоним для следующего числа
let three = succ two
three             // печатает 3
```

<a id="ru-evaluation"></a>

## 7. Вычисление

`evaluate(expr, env, max_steps=200000)` работает в три фазы.

### 7.1 Расширение окружения

До любой редукции `_expand_env` обходит терм и заменяет каждое свободное имя, которое есть в окружении, на сохранённое значение. Имя, связанное лямбдой внутри выражения, перекрывает запись окружения с тем же именем.

Имя `coin` обрабатывается здесь особо (раздел 9).

Расширение не заходит внутрь сохранённых значений. Значения окружения уже в нормальной форме и подставляются как есть.

### 7.2 Редукция по нормальному порядку

Редукция идёт шагами. `reduce_once` находит самый левый внешний бета-редекс и редуцирует его.

1. Бета-редукция: `Apply(Lambda(p, b), a)` становится `b`, где каждое свободное `p` заменено на `a`.
2. Если функциональная часть применения ещё может редуцироваться, сначала редуцируется она. Иначе редуцируется аргумент.
3. Тело лямбды тоже редуцируется, поэтому итог это полная нормальная форма, а не только головная часть.
4. Примитивы (`__fetch`, `__rmatch`, `__ifmatch`) выполняются, когда их аргументы готовы (раздел 11).

Нормальный порядок нужен, чтобы терм с нормальной формой приводился к ней, даже если некоторые аргументы не используются. Движок продолжает, пока ни один шаг не меняет терм. Если 200000 шагов не хватает, возникает `Evaluation limit reached (possible infinite recursion)`.

Каждый шаг просматривает терм, поэтому большие вычисления медленные.

### 7.3 Подстановка без захвата

`_substitute(expr, x, r)` заменяет `x` на `r` и не допускает захвата свободных переменных:

- Внутри `λx. ...` имя `x` перекрыто, поэтому там ничего не заменяется.
- Если связанная переменная `p` в теле является свободной в `r`, сначала переименовывается связанная переменная. `_fresh_var` пробует `p`, затем `p1`, `p2` и так далее, пока имя не окажется вне набора запрещённых имён.

Например, подстановка `y` в `λy. x` безопасна: связанная переменная переименовывается в `y1` до вставки `y`.

<a id="ru-output"></a>

## 8. Форматирование вывода и представление значений

В этом разделе объясняется, как выводятся результаты. Это задуманное и работающее поведение, а не ошибка.

Движок редукции всегда получает нормальную форму, то есть терм, состоящий только из лямбд и применений. Числа Чёрча, например `one`, это `λf. λx. (f x)`, а булево значение `true` это `λt. λf. t`. Это правильные нормальные формы, но их трудно читать. После редукции `format_value` узнаёт распространённые формы этих кодировок и печатает их как обычные значения. Декодирование применяется только к итоговому результату. Внутренние вычисления по-прежнему используют формы Чёрча.

Основные случаи:

| Вы вводите | Нормальная форма (внутренняя) | Печатается как |
|---|---|---|
| `zero` | `λf. λx. x` | `0` |
| `one` | `λf. λx. (f x)` | `1` |
| `two` | `λf. λx. (f (f x))` | `2` |
| `plus two three` | `λf. λx. (f (f (f (f (f x)))))` | `5` |
| `true` | `λt. λf. t` | `true` |
| `false` | `λt. λf. f` | `0` (см. примечание ниже) |
| `nil` | `λx. λt. λf. t` | `nil` |
| `pair one two` | `λf. ((f one) two)` | `(1, 2)` |
| `first (pair one two)` | `one` | `1` |
| `λx. x` | `(λx. x)` | `(λx. x)` (не распознано, печатается как терм) |

Правила, которые `format_value` применяет по порядку:

1. Проверка `nil`: терм вида `λx. λt. λf. t`, где три параметра различны, печатается как `nil`. Имя `nil` в окружении это `λx. true`, у которого эта форма.
2. Булево `true`: терм `λt. λf. t` (возвращается внешний параметр) печатается как `true`.
3. Число Чёрча: терм `λf. λx. f (f (... x))` с `n` применениями `f` печатается числом `n`. Ноль тоже считается, поэтому `λf. λx. x` печатает `0`.
4. Пара: терм `λf. ((f a) b)` печатается как `(a, b)`, где `a` и `b` форматируются по тем же правилам, рекурсивно. Поэтому пара пар может печататься как `((1, 2), 3)`.
5. Всё остальное печатается как полностью заключённый в скобки терм из AST, например `(λx. (x y))`.

Результат присваивания не печатается вообще. Результат инструкции-выражения всегда форматируется.

### 8.1 Важное примечание: false и zero печатаются одинаково

`false` это `λt. λf. f`. Число `zero` это `λf. λx. x`. Их структура одинакова, поэтому декодер печатает оба как `0`. Движок распознаёт форму терма и не знает, какой смысл вы имели в виду. Это следствие выбранных кодировок и `format_value`, и это задуманное поведение. Чтобы их различить, применяйте к значению `iszero` или `if`, а не читайте напечатанный вывод. Например, `not true` печатает `0`, что является булевым `false`.

### 8.2 Почему это нормально

Редуцированное значение печатается в самой читаемой форме. То, что `one` печатается как `1`, означает то же значение, что и `λf. λx. (f x)`, только в виде, который удобен для чтения. Нераспознанные термы, например `(λx. x)`, печатаются как терм, потому что это их нормальная форма, и у движка нет более короткого имени для них.

<a id="ru-coin"></a>

## 9. Значение coin

`coin` это особое имя, которое представляет случайный бит. Оно вычисляется как `zero` (печатается `0`) или `one` (печатается `1`).

Как это работает, по `_expand_env`: когда свободная переменная с именем `coin` встречается в выражении и в окружении есть и `zero`, и `one`, движок вызывает `random.choice` на этих двух значениях. Каждое вхождение `coin` выбирается отдельно.

Запись окружения для `coin` установлена в `zero` в `build_default_env`. Эта запись не используется для расширения, потому что специальная проверка выполняется раньше. Она нужна только для того, чтобы `coin` появлялся в списке `env`.

Примеры:

```
coin                 печатает 0 или 1, каждый раз случайно
plus coin two        печатает 2 или 3 (coin это 0 или 1, прибавляется к two)
pair coin coin       печатает (0, 0), (0, 1), (1, 0) или (1, 1)
```

В примере `pair coin coin` два вхождения выбираются независимо, поэтому возможны все четыре пары.

Сохранённые значения фиксированы:

```
c = coin             c выбирается один раз, при присваивании
plus c two           всегда используется один и тот же бит
```

Сохранённое значение не расширяется повторно, поэтому `c` сохраняет бит, полученный при присваивании. То же относится к любой записи окружения. Внутри пользовательской команды бота тело пересчитывается при каждом вызове, поэтому `coin` в теле случаен при каждом вызове.

`coin` не запрашивается как несвязанное имя (раздел 12). Его нельзя перезаписать присваиванием в том же выражении, минуя окружение.

<a id="ru-church"></a>

## 10. Церковное окружение (DEFAULT_ENV_SOURCE)

`build_default_env()` вычисляет записи `DEFAULT_ENV_SOURCE` по порядку, поэтому поздние записи могут ссылаться на ранние. `coin` задаётся после вычисления списка, как описано в разделе 9.

### 10.1 Булевы значения

| Имя | Определение | Печатается |
|---|---|---|
| `true` | `λt. λf. t` | `true` |
| `false` | `λt. λf. f` | `0` (раздел 8.1) |
| `and` | `λa. λb. ((a b) a)` | |
| `or` | `λa. λb. ((a a) b)` | |
| `not` | `λb. ((b false) true)` | |
| `if` | `λp. λa. λb. ((p a) b)` | |

Примеры: `and true false` печатает `0`. `or false true` печатает `true`. `if true one two` печатает `1`.

### 10.2 Пары и списки

| Имя | Определение | Примечание |
|---|---|---|
| `pair`, `cons` | `λx. λy. λf. ((f x) y)` | одинаковы |
| `first`, `car` | `λp. (p true)` | одинаковы |
| `second`, `cdr` | `λp. (p false)` | одинаковы |
| `nil`, `empty` | `λx. true` | одинаковы; печатается как `nil` |
| `null`, `isempty` | `λp. (p (λx. λy. false))` | одинаковы; `null nil` печатает `true` |
| `tree` | `λd. λl. λr. ((pair d) ((pair l) r))` | |
| `datum`, `left`, `right` | `first t`, `first (second t)`, `second (second t)` | |

Кодировка списков строится на парах. `cons` строит пару, `nil` отмечает конец, а `null` проверяет его.

### 10.3 Комбинаторы

| Имя | Определение |
|---|---|
| `I` | `λx. x` |
| `K` | `λx. λy. x` |
| `S` | `λx. λy. λz. ((x z) (y z))` |
| `B` | `λx. λy. λz. (x (y z))` |
| `C` | `λx. λy. λz. ((x z) y)` |
| `W` | `λx. λy. ((x y) y)` |

### 10.4 Числа Чёрча

| Имя | Определение | Печатается |
|---|---|---|
| `zero` | `λf. λx. x` | `0` |
| `one` до `ten` | `λf. λx. f^n x` | от `1` до `10` |
| `incr` | `λn. λf. λy. (f ((n f) y))` | следующее число |
| `plus` | `λm. λn. ((m incr) n)` | сложение |
| `times` | `λm. λn. ((m (plus n)) zero)` | умножение |
| `iszero` | `λn. ((n (λy. false)) true)` | возвращает `true` для нуля |
| `pred` | `λn. λf. λx. (((n (λg. λh. (h (g f)))) (λu. x)) (λu. u))` | предшественник, `pred zero` это `zero` |
| `sub` | `λm. λn. ((n pred) m)` | вычитание с усечением: `sub two five` печатает `0` |
| `numeq` | `λm. λn. ((and (iszero ((sub m) n))) (iszero ((sub n) m)))` | проверка равенства |

Отрицательных чисел, деления и вещественных чисел нет.

### 10.5 Фибоначчи

| Имя | Определение |
|---|---|
| `fibstep` | `λp. ((pair (second p)) ((plus (first p)) (second p)))` |
| `fib` | `λn. (first ((n fibstep) ((pair zero) one)))` |

`fib n` возвращает n-е число Фибоначчи, где F(0) = 0 и F(1) = 1. Он применяет `fibstep` n раз к паре (0, 1).

### 10.6 Пеано и биективные кодировки

Окружение по умолчанию не содержит типов в стиле Пеано и биективной двоичной кодировки. Числа это только числа Чёрча.

<a id="ru-primitives"></a>

## 11. Встроенные модули и примитивы

### 11.1 Модули

`import имя` копирует определения модуля в окружение.

| Модуль | Определения | Обёртка |
|---|---|---|
| `fetch` | `fetch` | `λu. (__fetch u)` |
| `fetcher` | `fetch` | то же, что `fetch` |
| `re` | `__rmatch`, `__ifmatch` | см. 11.3 и 11.4 |

Неизвестное имя даёт `Unknown module '<имя>'`.

### 11.2 fetch

`fetch` запрашивает веб-страницу. Его аргумент сначала редуцируется, затем запускается `_exec_fetch`:

1. Текст превращается в URL. `⠀` становится пробелом, `\` становится `.`, а `~` становится `=`. Пробелы по краям убираются.
2. Если нет префикса `http://` или `https://`, добавляется `https://`.
3. Параметры запроса после `?` перекодируются.
4. Запрос выполняется с User-Agent `Mozilla/5.0` и таймаутом 8 секунд.
5. `_to_plain_markdown` удаляет блоки `script`, `style` и `noscript`, превращает `<br>` и блочные теги в переводы строк, убирает остальные теги, раскодирует HTML, сжимает пробелы и удаляет пустые строки. Результат обрезается до 3000 символов.
6. Результат возвращается одним именем, пробелы заменены на `⠀`, а переводы строк сохранены как `⠀\n`.

Любая ошибка даёт `fetch failed: <причина>`.

Пример: после `import fetch` выражение `fetch example\com` запрашивает `https://example.com`.

### 11.3 rmatch

`rmatch s p` ищет в строке `s` регулярное выражение `p` через Python `re.search`.

- Если совпадение есть, результат это найденный текст.
- Если совпадения нет, результат это `nil`.

Кодирование шаблона (`_decode_regex`):

- `~` становится `.`, то есть любым символом.
- `||` становится `|`, то есть альтернацией регулярного выражения.
- Одиночный `|` альтернацией не является. Он поочерёдно заменяется на `(` и `)`, поэтому `a|b` становится `a(b`, что некорректно. Используйте `||`.
- `(`, `)` и `.` нельзя писать напрямую, потому что токенизатор их удаляет или разбивает по ним. Группы и буквальная точка недоступны.
- `⠀` становится пробелом и в строке, и в шаблоне.

Некорректный шаблон даёт `Invalid regex '<шаблон>': ...`.

### 11.4 ifmatch

`__ifmatch s p` возвращает церковское булево `true`, если шаблон совпадает с `s`, и `false` иначе. Используется то же кодирование шаблона, что и в `__rmatch`. Для выбора одной из двух веток используйте `if (__ifmatch s p) a b`.

### 11.5 Безопасность

Примитивы работают на машине хоста. `fetch` может запрашивать любой URL, доступный хосту. У него нет списка разрешённых адресов и аутентификации, поэтому не открывайте его ненадёжным пользователям без ограничений.

<a id="ru-input"></a>

## 12. Типы входных данных

Входные данные это имя, которое движок запрашивает у пользователя во время выполнения инструкции. Бот отвечает `<имя> = ?`, а следующее сообщение пользователя становится значением этого имени.

Правила берутся из двух функций в `module.py`.

`_unbound_vars(expr, env, bound=set())` ищет в выражении свободные имена. Для каждого имени задаются:

- `is_single_letter = len(expr.name) == 1 and expr.name.isalpha()`
- `is_question = expr.name.endswith("?")`

Имя считается интерактивным входом, только если выполнены все условия:

- оно не находится в `bound` (то есть не связано лямбдой в том же выражении);
- оно не находится в `env` (то есть ещё не определено);
- истинно `is_single_letter` или `is_question`.

`run_source(source, env=None, on_input=None)` вызывает `_unbound_vars` перед вычислением каждой инструкции. Для каждого возвращённого имени:

1. Если имени нет в `env`, вызывается `raw_val = on_input(var_name)`, который запрашивает ввод у пользователя.
2. `raw_val` разбирается и нормализуется, затем вычисляется с `env`, а результат сохраняется в `env[var_name]`.

Свободное имя, которое не удовлетворяет ни одному правилу, не запрашивается. Оно остаётся обычной свободной переменной в выражении.

### 12.1 Входные данные с суффиксом-вопросом

Имя, оканчивающееся на `?`, всегда является запрашиваемым входом, независимо от длины. Примеры: `x?`, `prompt?`, `name?`.

```
plus x? two          бот спрашивает: x? = ?
3                    ответ, затем печатает 5
```

Символ `?` является частью имени. Имя `x?` сохраняется под именем `x?`, а не `x`, поэтому `x` после этого остаётся неопределённым.

Поскольку правило проверяет только последний символ, имя, состоящее из одного `?`, тоже подходит. Такое имя запрашивается как `? = ?`.

### 12.2 Однобуквенные входные данные

Имя ровно из одного символа, для которого `str.isalpha()` истинно, является запрашиваемым входом. Примеры: `a`, `b`, `x`.

`isalpha()` принимает любую букву Unicode, а не только ASCII. Поэтому одна кириллическая буква, например `а`, тоже запрашивается.

```
plus a two           бот спрашивает: a = ?
three                ответ, затем печатает 5
```

Одиночная цифра или символ не запрашиваются. Цифры и знаки препинания не проходят `isalpha()`.

### 12.3 Неопределённые переменные

Свободное имя длиннее одного символа, которое не оканчивается на `?`, не запрашивается. Это неопределённая переменная. Движок обрабатывает её так:

- Разбор: токенизатор создаёт для неё узел `Var`, как и для любого другого имени. Разбор не проверяет, определено ли имя.
- Поиск в окружении: `_expand_env` заменяет имя, только если оно есть в `env`. Иначе `Var` остаётся без изменений.
- Вычисление: свободная `Var` не является функцией и не редуцируется, поэтому остаётся в результате как символ. Печатается по имени.

Примеры:

```
foo                  печатает foo
plus foo two         печатает терм, который всё ещё содержит foo, а не число
```

В `plus foo two` имя `plus` определено в `env`, поэтому раскрывается. `foo` не определено и не запрашивается, поэтому остаётся в результате как символ. Итог это невычисленный терм, содержащий `foo`.

Имя, определённое в `env`, никогда не запрашивается, даже если оно из одной буквы. Имя, связанное лямбдой в том же выражении, тоже никогда не запрашивается:

```
λa. plus a two      a связано лямбдой, поэтому запрос не показывается
```

Если нужно, чтобы длинное имя запрашивалось, оканчивайте его на `?` (раздел 12.1) или сначала задайте его присваиванием.

<a id="ru-bot"></a>

## 13. Команды бота ВКонтакте в start.py

Бот ВКонтакте использует тот же движок. Его правила:

- Работают только живые пользователи (положительный user id). Боты игнорируются.
- Сообщение считается лямбда-кодом, если его первая инструкция разбирается и оно начинается с `env`, `coin`, `import `, либо содержит `(`, `)`, `λ`, `=` или `;`.
- Сообщение, начинающееся с `/`, является командой бота, а не лямбда-кодом.
- Результаты выводятся с переносами строк. Если ввод был нормализован и в нём нет `;`, ответ показывает нормализованную форму, стрелку `→` и результат.
- Ошибки возвращаются как `Error: <сообщение>`.
- Когда движок запрашивает входные данные, бот отвечает `<имя> = ?` (раздел 12). Ожидание очищается после успеха или ошибки.

### 13.1 /newenv

Создаёт пользовательскую команду, которая живёт заданное число часов.

Синтаксис:

```
/newenv <имя> = <инструкция1>; <инструкция2>; ...
/newenv <имя> nil
```

Шаги:

1. Отправьте `/newenv double = λn. plus n n`.
2. Бот спрашивает: `⏳ How many hours should double live? (1–24)`. Этот текст выводится на английском, как в коде.
3. Ответьте целым числом от 1 до 24. Подтверждение: `✅ Saved double for <N>h (in this subcommunity)` (в сообществе) или `(in your DM)` (в личных сообщениях).

Правила:

- Имя может начинаться с `/`. Сохранённое имя это введённое имя в нижнем регистре. Если сохранить `/double`, вызывать нужно `/double`. Если сохранить `double`, вызывать нужно `double`.
- Имя должно состоять из латинских букв или цифр, после необязательного `/`. Иначе ответ: `Error: Command name must be letters/digits (with optional leading '/').`
- Каждая инструкция разбирается при сохранении. Ошибка разбора возвращает `Error in expression: <сообщение>`. `import <модуль>` принимается только для имён из `BUILTIN_MODULES`.
- Часы должны быть целым числом от 1 до 24. Другой ввод возвращает `Please enter a whole number of hours from 1 to 24.`, а число вне диапазона даёт `Hours must be between 1 and 24.`
- `/newenv <имя> nil` сразу удаляет команду и отвечает `🗑️ Deleted <имя>.`
- Хранение только в памяти. Каждая запись истекает через свои часы. В групповых чатах она хранится для чата, в личных сообщениях для ЛС.

Вызов команды: `<имя> <аргумент>` применяет сохранённое тело к аргументу. Аргумент добавляется к последней инструкции. Если она имеет вид `имя = выражение`, аргумент применяется к `выражению`.

<a id="ru-limits"></a>

## 14. Ограничения и известные проблемы

### Язык

- Нет деления, отрицательных чисел, вещественных чисел и строковых значений помимо имён.
- Числа только Чёрча. `sub` усекает до нуля.
- `false` и `zero` оба печатаются как `0` (раздел 8.1).
- Точки вне параметра лямбды отбрасываются, поэтому `a.b` читается как `a b`.
- Обычная обратная косая черта лямбдой не является. Лямбдами являются только `\lambda`, `λ`, `Λ` и `𝜆`.
- `λxy.` это один параметр с именем `xy`. Сокращённая запись нескольких параметров не поддерживается.
- Точка должна стоять сразу после параметра (`λx.`), а не после пробела.
- Нормальный порядок редуцирует под связывателями и тоже редуцирует неиспользуемые аргументы. Термы, у которых есть нормальная форма, могут считаться медленно, а незавершающиеся термы останавливаются на 200000 шагах.
- Каждый шаг просматривает весь терм, поэтому большие вычисления медленные.
- Присваивания вычисляются сразу.
- Многосимвольные неопределённые имена не запрашиваются (раздел 12.3).
- Выражения глубже предела рекурсии (в `module.py` он равен 20000) вызывают `RecursionError`, который не является `LambdaCalculusError`.

### Регулярные выражения и fetch

- Одиночный `|` не является альтернацией (раздел 11.3). Используйте `||`.
- Шаблоны не могут содержать группы или буквальную точку.
- У `fetch` нет списка разрешённых адресов и аутентификации. Вывод ограничен 3000 символами.

### Бот

- Всё состояние в памяти. Перезапуск очищает пользовательские команды, незавершённые присваивания и ожидание ввода.
- Проверка `_looks_like_lambda` решает, является ли сообщение кодом. Обычные предложения с `(` или `=` могут быть приняты за код.

<a id="ru-examples"></a>

## 15. Примеры

Результаты ниже выведены чтением `module.py`. В этом обзоре их не выполняли. Проверьте их в боте, прежде чем полагаться на них.

Арифметика:

```
plus two three        печатает 5
times two three       печатает 6
pred five             печатает 4
sub two five          печатает 0
fib ten               печатает 55
```

Булевы значения:

```
iszero zero           печатает true
not true              печатает 0       (булево false)
numeq two two         печатает true
```

Пары:

```
first (pair one two)  печатает 1
pair one two          печатает (1, 2)
```

Присваивание:

```
double = λn. plus n n
double three          печатает 6
```

Запрос свободного имени (бот спрашивает `a = ?`):

```
plus a two            бот спрашивает: a = ?
three                 ответ, затем печатает 5
```

Coin:

```
coin                  печатает 0 или 1, случайно
plus coin two         печатает 2 или 3, случайно
```

Регулярные выражения:

```
rmatch hello hel~o    печатает hello
rmatch hello xyz      печатает nil
if (__ifmatch hello h~llo) yes no    печатает yes
if (__ifmatch cat dog||cat) found missing    печатает found
```

Пользовательская команда бота в ЛС на 2 часа:

```
/newenv double = λn. plus n n
```

На запрос часов ответьте `2`. Затем отправьте `double two`, что напечатает 4. Удалить: `/newenv double nil`.


<a id="ru-regex"></a>

## 16. Регулярные выражения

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

<a id="ru-delays"></a>

## 17. Задержки и ограниченная рекурсия

Этот раздел объясняет, как отложить вычисление в лямбда-исчислении, как его запустить и как церковные числа управляют ограниченной итерацией (например, `fib`). Исходный код бота (`main.py`, `handlers/start.py`) не содержит рекурсии и примитивов задержки. Всё здесь является лямбда-исчислением, которое выполняет движок.

### 1. Оборачивание вычисления (thunk)

Выражение откладывается, если поместить его под абстракцию, параметр которой не используется:

```
λd. expr
```

Тело `expr` не нужно, пока функцию не применят. Конструкция `λd. ...` называется thunk.

Движок использует нормальный порядок редукции и редуцирует под binder-ами, то есть тело лямбды тоже редуцируется. Thunk не останавливает редукцию внутри своего тела. Он только определяет, когда тело подставляется в большее выражение. Например, `λd. omega`, где `omega` зацикливается, всё равно будет редуцироваться при нормализации терма, поэтому не оборачивайте в thunk незавершающийся код.

### 2. Запуск thunk

Запуск означает применение thunk к аргументу. Обычно используют `I` (`λx. x`), так как он возвращает то, что получил:

```
(λd. plus two three) I        // запускает thunk, даёт 5
```

Аргумент игнорируется `λd.`, поэтому подойдёт любое значение. `I` является соглашением.

### 3. Задержка ветки условия

Если должна выполниться только одна ветка условия, оберните обе ветки и запустите выбранную:

```
(if true (λd. one) (λd. two)) I        // даёт 1
(if false (λd. one) (λd. two)) I       // даёт 2
```

`if` выбирает функцию. Только она применяется к `I`, поэтому невыбранная ветка никогда не запускается. Без оборачивания обе ветки были бы аргументами и нормализовались бы до выбора (см. примечание в разделе 1).

### 4. Церковные числа как повторители

Церковное число `n` применяет функцию `n` раз:

```
n f x = f (f ... (f x))   // n применений f
```

Число само является циклом фиксированной длины. Выражение `three step init` выполняет `step` ровно три раза. Бесконечного цикла нет, потому что количество зафиксировано при построении числа.

### 5. Пример: Фибоначчи без комбинатора неподвижной точки

В окружении по умолчанию определено:

```
fibstep = λp. ((pair (second p)) ((plus (first p)) (second p)))
fib     = λn. (first ((n fibstep) ((pair zero) one)))
```

Состояние это пара `(a, b)`, начинается с `(0, 1)`. Каждый `fibstep` переводит `(a, b)` в `(b, a + b)`. Применение `fibstep` `n` раз даёт `(F(n), F(n+1))`, а `first` извлекает `F(n)`.

```
fib zero     // 0
fib one      // 1
fib five     // 5
```

Рекурсия не нужна. Число шагов равно числу `n`, что и делает итерацию ограниченной.

### 6. Выбор между вычислением и задержкой

- Используйте обычный аргумент, если значение дешёвое и всегда нужно.
- Используйте thunk `λd. expr`, если значение нужно не всегда (например, одна ветка условия).
- Используйте церковное число с шаговой функцией, если нужно фиксированное число повторений.

### 7. Создание задержек (сжигание шагов через церковные числа)

Поскольку в чистом лямбда-исчислении нет встроенного sleep() или системных часов, VKLambda создаёт задержки, сжигая шаги β-редукции с помощью церковных чисел, прежде чем вернуть значение.

Как это работает:

Церковное число N применяет функцию f к аргументу x ровно N раз:

```
N f x = f(f(...f(x)...))   (N раз)
```

Если передать тождественную функцию (λx. x) (или I) как f, а целевое выражение как x, вычислитель выполнит N шагов β-редукции, прежде чем вернуть ваше значение без изменений:

```
(((ten two) (λx. x)) Hello!)
```

Управление длительностью задержки через церковное возведение в степень:

В церковном кодировании применение одного церковного числа к другому вычисляет возведение в степень (B^A):

- `(two ten)` -> 10^2 = 100 шагов редукции (короткая пауза)
- `(ten two)` -> 2^10 = 1 024 шага редукции (пауза около 0,5–1 секунды)
- `(four (two four))` -> (2^4)^4 = 16^4 = 65 536 шагов редукции (пауза около 1–2 секунд)

Повторно используемый помощник wait:

```
wait = (λn. (λv. ((n I) v)));
((wait (four (two four))) Ready!)
```

Важная защита (max_steps = 200 000):

Цикл evaluate() в VKLambda ограничен max_steps=200000, чтобы бесконечные циклы не заморозили бота. Держите показатели задержек ниже 200 000 шагов (например, `(four (two four))` = 65 536), чтобы задержка завершалась без ошибки "Evaluation limit reached".

<a id="ru-math"></a>

## 18. Арифметика и условия

Этот раздел описывает церковные числа, арифметические макросы, церковное возведение в степень, церковные булевы значения, `if` и то, как результат выводит `format_value`. Определения макросов взяты из `DEFAULT_ENV_SOURCE`.

### 1. Церковные числа

Число `n` это функция, которая применяет `f` к `x` ровно `n` раз:

```
zero  = λf. λx. x
one   = λf. λx. (f x)
two   = λf. λx. (f (f x))
three = λf. λx. (f (f (f x)))
```

`zero`, ..., `ten` определены так. Вывод показывает количество, поэтому `two` выводит `2`.

### 2. Следующее число и сложение

```
incr = λn. λf. λx. f (n f x)
plus = λm. λn. ((m incr) n)
```

`incr` добавляет одно применение `f`. `plus m n` применяет `incr` `m` раз к `n`.

Пошагово, `plus two three`:

```
((two incr) three)
= (incr (incr three))
= (incr four)
= five
```

Выводит `5`.

### 3. Умножение

```
times = λm. λn. ((m (plus n)) zero)
```

`times m n` прибавляет `n` к нулю `m` раз. Пример: `times two three` даёт `six`. Выводит `6`.

### 4. Церковное возведение в степень

В церковных числах `m^n` это число `n`, применённое к основанию `m`: `n m`.

```
(n m)   // основание m применено n раз к ...
```

Пример: `two three` равно 3^2 = 9. Проверьте `((two three) incr) zero`, которое даёт `9` (`three incr` прибавляет 3, и это применяется три раза):

```
((two three) incr) zero  // 9
```

### 5. Предшественник и вычитание

```
pred = λn. λf. λx. (((n (λg. λh. (h (g f)))) (λu. x)) (λu. u))
sub  = λm. λn. ((n pred) m)
```

`pred zero` остаётся `zero`. `sub m n` это вычитание с обрезанием до нуля, поэтому `sub two five` выводит `0`.

### 6. Проверка на ноль и равенство

```
iszero = λn. ((n (λy. false)) true)
numeq  = λm. λn. ((and (iszero ((sub m) n))) (iszero ((sub n) m)))
```

`iszero` возвращает `true` для нуля, иначе `false`. `numeq m n` равно `true`, если `m` и `n` равны.

### 7. Церковные булевы значения

```
true  = λx. λy. x
false = λx. λy. y
```

`true` выбирает первый аргумент, `false` выбирает второй. Они используются в `if`:

```
if = λp. λa. λb. ((p a) b)
```

```
if true one two     // 1
if false one two    // 2
```

### 8. Логические макросы

```
and = λa. λb. ((a b) a)
or  = λa. λb. ((a a) b)
not = λb. ((b false) true)
```

Примеры: `and true false` даёт `false`, выводится `0`. `or false true` даёт `true`, выводится `true`.

### 9. Как выводятся результаты (`format_value`)

Движок приводит терм к нормальной форме, затем `format_value` распознаёт форму:

- `λf. λx. x` выводит `0`, так же как `false` (см. предупреждение ниже).
- `λf. λx. f (f ... x)` с `n` применениями `f` выводит `n`.
- `λt. λf. t` выводит `true`.
- `λx. λt. λf. t` выводит `nil`.
- `λf. ((f a) b)` выводит `(a, b)`, части форматируются рекурсивно.
- Всё остальное выводится как терм в нормальной форме.

Предупреждение: `false` и `zero` имеют одинаковую форму (возвращается второй параметр), поэтому выводятся одинаково (`0`). Для проверки значения используйте `iszero` или `if`, а не вывод. Например, `not true` выводит `0`, что является булевым `false`.

### 10. Проверка результатов

```
plus two three       // 5
times two three      // 6
sub five two         // 3
sub two five         // 0
if (iszero zero) yes no
```

<a id="ru-multi"></a>

## 19. Несколько входных данных и /newenv

### 1. Что считается входным данным

Входное данное это свободное имя в выражении, которое ещё не определено. Когда движок до него доходит, вычисление приостанавливается, и бот спрашивает вас в чате. Ваше следующее сообщение становится значением, и вычисление продолжается.

Свободное имя запрашивается, если выполняется одно из условий:

- **Вопрос-фраза.** Имя заканчивается на `?`. Бот отправляет этот текст как сообщение-запрос. Пробелы в вопросе пишите как шрифтовой пробел `⠀` (U+2800), чтобы весь вопрос оставался одним токеном. Не ставьте внутри вопроса `(` и `)`, используйте квадратные скобки, например `[a/b]`, чтобы парсер не разбивал токен.
- **Однобуквенная переменная.** Имя состоит из одной латинской буквы, например `x`, `y` или `z`. Бот спрашивает `x = ?`.

Любое другое свободное имя не запрашивается и остаётся свободной переменной. Имя также не запрашивается, если оно уже есть в окружении или связано лямбдой в том же выражении.

### 2. Вопросы с шрифтовым пробелом

Используйте `⠀` вместо обычных пробелов внутри вопроса и не ставьте скобки:

```
name = What's⠀your⠀name?;
((pair Hello,) name)
```

Бот отправляет `What's your name?` как запрос. Ваш ответ сохраняется под именем `name?`, и вторая инструкция выводит пару из `Hello,` и вашего ответа.

Чтобы спросить с вариантами, используйте квадратные скобки:

```
q = Pick⠀one⠀[a/b]?;
q
```

### 3. Однобуквенные входные данные

```
plus x y
```

Бот спрашивает `x = ?`, затем `y = ?`. Результат это сумма. Учитываются только латинские буквы. Одиночная кириллическая буква, например `а`, не запрашивается, поэтому используйте имя вида `x?`.

### 4. Как разбирается ваш ответ

Ваш ответ читается одним из трёх способов:

- **Лямбда-выражение.** Если ответ содержит скобки, `λ`, `\lambda`, `Λ` или `𝜆`, движок вычисляет его как код. Например `(plus two three)` или `\lambda x. x`.
- **Встроенное имя.** Если ответ совпадает с именем из окружения, например `four`, `true` или `zero`, входное данное связывается с этим встроенным значением.
- **Обычное слово или фраза.** Любой другой ответ, например `Sveta` или `New York`, превращается в один токен через `⠀` и связывается как значение. `New York` становится `New⠀York`, поэтому парсер не падает из-за пробела.

### 5. Последовательный запрос

Входные данные запрашиваются в порядке появления в выражении, по одному на ответ. Нужно ответить на каждый запрос до запуска инструкции. Сообщение, начинающееся с `/`, считается командой, а не ответом, поэтому запрос остаётся открытым.

### 6. Комбинирование входных данных в одной инструкции

Можно записать оба входа в одном выражении или разнести их по инструкциям с помощью имени:

```
total = plus x? y?
total
```

Первая строка запрашивает `x?` и `y?`, затем сохраняет результат в `total`. Вторая строка его выводит.

Входные данные не сохраняются между отдельными сообщениями, кроме именованного результата. Сохранённое значение существует только в чате, который его запросил, и ответ используется только для инструкции, которая его запросила.

### 7. Программа с двумя входными данными

Напишите лямбду, которая принимает оба значения, и примените её к входам:

```
add2 = λa. λb. plus a b
add2 x? y?
```

Параметры `a` и `b` связаны лямбдой, поэтому не запрашиваются. `x?` и `y?` запрашиваются.

### 8. Проверка регулярными выражениями через ifmatch в викторине

`ifmatch строка шаблон ветка-истина ветка-ложь` возвращает первую ветку, если шаблон совпадает со строкой, иначе вторую. Шаблон записывается между разделителями `|`. Каждый `|` превращается в скобку, поэтому `|?i|^is$` читается как `(?i)^is$`, то есть совпадение без учёта регистра для `is`.

Ниже полная команда `/newenv`: викторина с двумя вопросами и вариантами в квадратных скобках, которая подсчитывает баллы:

```
/newenv /a1quiz =
  import re;
  q1 = 1-⠀She⠀___⠀from⠀Russia⠀[am/is/are]?;
  s1 = ifmatch q1 |?i|^is$ one zero;
  q2 = 2-⠀___⠀you⠀like⠀coffee⠀[Do/Does]?;
  s2 = ifmatch q2 |?i|^do$ one zero;
  total = plus s1 s2;
  if (numeq total two) Perfect⠀2/2! ((pair Score:) total)
```

Шаблон `|?i|^is$` совпадает с ответом `is`, `Is` или `IS`. Якоря `^` и `$` дают совпадение только со всем ответом, поэтому `is not` не совпадёт.

### 9. Определение повторно используемой команды через /newenv

`/newenv` сохраняет команду для одного чата (чат подсообщества или ваш личный диалог с ботом). Синтаксис:

```
/newenv <имя> = <stmt1>; <stmt2>; ...
```

Имя может начинаться с `/`, который удаляется. Оно должно содержать только латинские буквы и цифры. Инструкции разделяются `;`. Для встроенных модулей разрешено `import <модуль>`.

После корректной команды бот спрашивает:

```
⏳ How many hours should <имя> live? (1–24)
```

Ответьте целым числом от 1 до 24. Команда сохраняется и истекает через указанное количество часов.

Пример:

```
/newenv /double = λx. plus x x
6                     // ответ на вопрос о часах
/double 3             // выводит 6
```

Вызов: отправьте имя команды и необязательный аргумент. Если аргумент есть, бот применяет последнее утверждение к нему. Для `name = rhs` он выполняет `name = (rhs arg)` и выводит `name`. Иначе выполняет `(last arg)`.

Запросы входных данных работают и внутри команд. Если тело команды использует вопрос-фразу или однобуквенное имя, бот запросит его при вызове команды.

Удаление: `/newenv <имя> = nil` удаляет команду в текущем чате.

Заметки:

- Команды привязаны к чату. Команда, заданная в одном чате, не видна в другом.
- Команды проверяются на синтаксис только при определении. Ошибки выполнения появляются при вызове.
- Команда пересчитывается при каждом вызове, поэтому `coin` в теле каждый раз случайный.
- Истёкшие команды удаляются при следующем поиске.

[Наверх](#top)
