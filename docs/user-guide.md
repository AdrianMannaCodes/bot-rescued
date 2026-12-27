# VKLambda User Guide

VKLambda is the lambda calculus environment you use in the VK bot. You type lambda expressions or short statements into a chat, and the bot evaluates them and replies with the result. This guide is written for someone using the bot, not for someone reading its code. It follows a fixed order: first the lambda calculus fundamentals, then math, logic, text, regex and URLs, then bot commands and environments, and finally limits and troubleshooting.

Quick start: send `two` and the bot replies `2`. Send `plus two three` and it replies `5`. Everything below builds on these two ideas.

---

## Part 1. Lambda calculus fundamentals

### 1.1 What lambda calculus is

Lambda calculus is a very small language with one kind of data, the function, and one way to compute, applying functions to arguments. VKLambda uses nothing else. Numbers, booleans, pairs and lists are all built from functions. That is why the bot can compute with them and also why the syntax looks unusual at first.

### 1.2 Writing a function: the lambda

A function is written `λx. body`. Read it as: "a function that takes one input, calls it `x`, and returns `body`".

- `λx. x` is the identity function. It returns whatever it is given.
- `λx. λy. x` is a function that takes `x` and returns a function that ignores its input and always gives back `x`.

You can type the lambda as `λ`, `\lambda`, `Λ` or `𝜆`. They all mean the same thing.

The parameter is the single word directly after `λ`. Always put a dot after the parameter, with no space before it: `λx. x` is correct, `λx .x` is not. Two parameters are written as nested lambdas: `λx. λy. x`. The shorthand `λx y. x` is not supported.

### 1.3 Terms and variables

Everything you type is a term. A term is one of three things:

- A variable, which is a name such as `x`, `plus` or `two`.
- A lambda, such as `λx. x`.
- An application, which is one term applied to another, such as `f x`.

Names are any run of characters without spaces, parentheses or `λ`. A dot that is not right after a lambda parameter is dropped, so `example.com` is read as two names. Use the URL rules in Part 2.7 for web addresses.

### 1.4 Applying functions

Put two terms next to each other with a space to apply the first to the second: `f x` means "apply `f` to `x`".

Application is grouped from the left. `f a b` means "apply `f` to `a`, then apply the result to `b`". So `plus two three` is `((plus two) three)`.

Use parentheses to group:

- `f (g x)` applies `f` to the result of `g x`.
- `(λx. x) y` ends the lambda before `y`.

The body of a lambda extends as far right as it can, up to a closing parenthesis or the end of the statement. `λx. f x y` means `λx. (f x y)`.

### 1.5 How evaluation works

When you send an expression, the bot repeatedly replaces an application of a lambda with the body, substituting the argument for the parameter. This is called beta reduction. It always works on the leftmost, outermost application first, which is called normal order. The bot keeps going until nothing else can be replaced, and then it shows the final form.

For example, `(λx. x) two` replaces `x` with `two` and gives `two`, which the bot shows as `2`.

The bot has a step limit, so an expression that never finishes is stopped (see Part 4).

### 1.6 Church encodings

VKLambda gets numbers and booleans from Church encodings, which are just functions:

- The boolean `true` is `λt. λf. t`. It picks its first argument. The boolean `false` is `λt. λf. f`. It picks its second.
- The number `n` is a function that applies another function `n` times to a value. `zero` applies it 0 times, `one` once, `two` twice, and so on.

You do not have to write these yourself. The bot defines `true`, `false`, `zero`, `one` through `ten`, `pair`, `nil` and more. Their printed form is converted back to plain values, as described next.

### 1.7 How results are shown

You see a readable form of the result, not the raw function:

- `two` shows `2`, `plus two three` shows `5`.
- `true` shows `true`. `nil` shows `nil`.
- `pair one two` shows `(1, 2)`.
- A result that is not one of these forms is shown as a lambda term, for example `(λx. x)`.

One important detail: `false` and `zero` both show as `0`. The bot cannot tell which you meant from the printed result alone. Use `iszero` or `if` to test a value.

### 1.8 Your first expressions

Try these in order:

```
zero
one
succ = incr
succ two                  // 3
plus two three            // 5
λx. x                     // shown as (λx. x)
```

Lines after `//` are comments and are ignored.

---

## Part 2. Building up: math, logic, text, regex and URLs

### 2.1 Math with Church numerals

Numbers are `zero` through `ten`. Arithmetic functions are built in:

| Expression | Result |
|---|---|
| `plus two three` | `5` |
| `times two three` | `6` |
| `incr four` | `5` |
| `pred three` | `2` |
| `sub two five` | `0` (no negative numbers) |
| `iszero zero` | `true` |
| `numeq two two` | `true` |

There are no negative numbers, no division and no decimals. `sub` never goes below zero.

### 2.2 Logic: booleans and if-then-else

| Expression | Result |
|---|---|
| `true` | `true` |
| `false` | `0` (same as zero, see 1.7) |
| `not true` | `0` |
| `and true false` | `0` |
| `or false true` | `true` |
| `if true one two` | `1` |
| `if (iszero zero) one two` | `1` |

`if` takes a boolean and two values. It returns the first value when the boolean is true, and the second otherwise.

### 2.3 Pairs and lists

| Expression | Result |
|---|---|
| `pair one two` | `(1, 2)` |
| `first (pair one two)` | `1` |
| `second (pair one two)` | `2` |
| `nil` | `nil` |
| `null nil` | `true` |

A list is built with `cons` and ends with `nil`. `null` tests whether a list is empty.

### 2.4 Combinators

The bot also defines `I` (identity), `K` (constant), `S`, `B`, `C` and `W`. Try `I two` for `2`, or `K one two` for `1`.

### 2.5 Fibonacci

`fib n` returns the n-th Fibonacci number with F(0) = 0 and F(1) = 1. `fib five` shows `5`. It uses repeated application of `fibstep`, so large inputs take many steps (see Part 4).

### 2.6 Text: `import re` and `cat`

To use text tools, load the regex module once in your chat:

```
import re
```

This adds `rmatch`, `ifmatch` and `cat`.

`cat a b` joins two values into one string with no space between them:

```
import re
cat hello world           // helloworld
cat two three             // 23
```

A number such as `two` is turned into its digit count, `2`, before it is joined. Arguments are split on spaces, so each argument must be one word or one number.

### 2.7 Regex: `rmatch` and `ifmatch`

With `import re` loaded, you have two search functions. The first argument is the text to search and the second is the pattern.

- `rmatch text pattern` returns the matched text, or `nil` if nothing matches.
- `ifmatch text pattern` returns `true` if the pattern matches, and `false` otherwise.

Because the bot's syntax cannot write some characters directly, patterns are written with these substitutions:

| You write | Meaning in the pattern |
|---|---|
| `~` | `.` (any single character) |
| `⠀` (braille blank, U+2800) | a space |
| `\|\|` (two bars) | `\|` (alternation: either side matches) |

A single `|` does not work as alternation. Use two bars `||`.

The tokenizer also removes or splits parentheses and dots, so you cannot write groups `( )` or a literal `.` in a pattern. Use `~` where you need any character.

Examples:

```
import re
rmatch hello hel~o                // hello
rmatch hello xyz                  // nil
ifmatch hello hel~o               // true
rmatch hello he||ya               // nil
rmatch hey he||ya                 // hey
rmatch hello⠀world hello⠀wo~ld    // hello⠀world (⠀ shows as a space)
```

The `⠀` in the subject and in the pattern both stand for spaces. When you need a space inside a word, type `⠀` instead of a normal space.

If the pattern is invalid, the bot replies with an error that starts `Invalid regex`.

### 2.8 URLs and web pages: `import fetch`

To read a web page, load the fetch module:

```
import fetch
```

This adds `fetch`. Give it a URL written with the following rules:

- Write the address without spaces. A plain `example\com` is read as `example.com`, because a backslash becomes a dot.
- `~` becomes `=`, so query parameters can be written as `a~1`.
- If the address does not start with `http://` or `https://`, `https://` is added for you.
- A `⠀` inside the address is turned into a space.

Example:

```
import fetch
fetch example\com                 // https://example.com
```

The bot downloads the page with an 8 second timeout, removes scripts and styles, strips the HTML tags, and keeps the readable text. The result is cut to 3000 characters. Spaces in the text come back as `⠀`, so you can pass the result to `rmatch` or `cat`:

```
import fetch
import re
ifmatch (fetch example\com) Example   // true if the page text contains Example
```

If the page cannot be reached, the bot replies `fetch failed` with the address and the reason. A page that returns nothing readable comes back as `(empty)`.

Note on privacy: the bot fetches any address it is given, with no allow list. Do not send private or internal addresses.

---

## Part 3. Bot commands, environments and recipes

### 3.1 Statements and assignments

You can send several statements in one message, separated by `;` or by new lines. Name a value with `=`:

```
three = plus two one
three                     // 3
let double = times two
double three              // 6
```

An assignment stores the value and prints nothing. The stored value stays fixed for the rest of that message, but it is not saved between messages. Use `/newenv` (3.4) to keep a definition.

### 3.2 Inputs: the bot asks you

If an expression contains a single-letter name, or a name ending with `?`, the bot treats it as a question and replies with `x = ?` (or `name? = ?`). Send the value as your next message. Example:

```
plus a two                // bot replies: a = ?
3                         // bot replies: 5
```

Anything else that is not defined, such as `unknown`, is not asked for. It is just shown as an unreduced term.

### 3.3 Randomness with coin

`coin` is a random bit. Each use is chosen separately, so `coin` shows `0` or `1`. `pair coin coin` can show any of `(0, 0)`, `(0, 1)`, `(1, 0)` or `(1, 1)`. A name assigned to `coin` keeps the value it got.

### 3.4 Your own commands with /newenv

`/newenv` saves a command for the current chat:

```
/newenv double = λn. plus n n
```

The bot asks how many hours the command should last, from 1 to 24. Reply with a number, and it confirms the command is saved for that many hours. You can then call it by name, with an optional argument:

```
double three              // 6
```

Rules:

- Commands are local to one chat. A command made in a group chat is not visible in your private chat, and the reverse.
- In a group chat, only group members can use commands and `/newenv`. In a private chat, only you can.
- Remove a command with `/newenv name = nil`.
- A command is checked for syntax when you define it. Runtime errors show up when you call it.
- Commands expire automatically after the hours you chose.

### 3.5 Timers with /timer

`/timer <mins>` starts a timer for the number of minutes you give:

```
/timer 10                 // bot replies: Timer set for 10 min.
                          // ten minutes later: Time's up (10 min)!
```

The number must be a non-negative number, with an optional decimal point. Anything else gets `Usage: /timer 10`. Timers are kept in memory, so if the bot restarts, a running timer is lost without a message.

### 3.6 Practical recipes

These work with the commands above:

- Check a number is even, with the helper `iszero` on a remainder: for example, define `halve = λn. ...` yourself and test it with `iszero`.
- Repeat a value: `plus` applied to itself, as in `plus two two` for `4`.
- Find a word in a page: `import fetch`, `import re`, then `ifmatch (fetch example\com) Example`.
- Build a shortcut: `/newenv square = λn. times n n`, then `square three` for `9`.
- Set a reminder: `/timer 15`, then ask for the next step in your own message.

---

## Part 4. Limits, troubleshooting and tips

### 4.1 Step limit

Evaluation stops after 200000 reduction steps. The bot replies `Evaluation limit reached (possible infinite recursion)`. This usually means the expression does not finish, for example a term that applies itself to itself. Simplify it, or use a smaller number.

### 4.2 Errors with line numbers

When a statement fails, the reply starts with `Line N:`, where N is the line in your message where that statement begins. Fix that line and resend.

Common errors:

- `Missing closing ')'`: a `(` has no matching `)`.
- `Unexpected ')'`: there is an extra `)`.
- `Expected parameter name after λ` or `Expected '.' after λx`: check the lambda has a name and a dot directly after it.
- `Empty expression`: a pair of parentheses with nothing inside.
- `Unknown module 'name'`: the module name after `import` is not one of `re` or `fetch`.
- `Invalid variable name before '='`: names cannot contain spaces, parentheses, dots or `λ`.
- `Invalid regex`: the pattern is not valid after the substitutions in 2.7.
- `fetch failed`: the page could not be reached, or it timed out after 8 seconds.

### 4.3 Timeouts and size

Fetched text is cut to 3000 characters. Very large computations, such as Fibonacci on large inputs or long chains of `plus`, can hit the step limit or run slowly, since every step scans the expression.

### 4.4 Tips

- Send one statement at a time while you are learning, and check each result before building on it.
- Use `env` to list the names defined in your chat, with their values.
- If you get an unexpected printed form, remember `false` and `zero` both show as `0`, and a lambda that is not a known shape is shown as a term.
- Use `//` comments to note what each line does.
- Remember `import re` and `import fetch` are needed in each chat before their functions work.
- Patterns use `~` for any character, `⠀` for a space, and `||` for alternation. Single `|` does not work.
