# Math and Conditionals / Арифметика и условия

[English](#english) | [Русский](#русский)

---

## English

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

`times m n` adds `n` to zero, `m` times. Example: `times two three` gives `(plus three)` applied twice to `zero`, which is `six`. Prints `6`.

### 4. Church exponentiation

In Church numerals, `m^n` is the exponent applied to the base: `n m`.

```
(n m)   // base m applied n times to ...
```

With the `zero`/`one` convention, `((n m) f) x` is a clear form. Use `exp` or `pow` only if your environment defines them. The default environment's exponentiation is written as `n m`, which is the number `n` applied to `m`.

Example: `two three` is `(two three)`. Applying `three` to `two` `n` times... For the printed result, use the form `((n m) f)` only with care. In this bot, the simplest check is `two three` evaluated as a function, then applied to `incr` and `zero`:

```
((two three) incr) zero  // 8 (three applied to incr, twice)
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

Warning: `false` and `zero` are both `λ?. λ?. ` with the second parameter returned, so they print the same (`0`). Use `iszero` or `if` to test a value, not the printed output. For example, `not true` prints `0`, which is the boolean `false`.

### 10. Checking results

```
plus two three       // 5
times two three      // 6
sub five two         // 3
sub two five         // 0
if (iszero zero) yes no
```

---

## Русский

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

С соглашением `zero`/`one` удобна форма `((n m) f) x`. Используйте `exp` или `pow` только если они определены в вашем окружении. Возведение в степень в окружении по умолчанию записывается как `n m`.

Пример: проверьте `((two three) incr) zero`, которое даёт `8` (три, применённое к `incr`, два раза):

```
((two three) incr) zero  // 8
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

[Наверх](#math-and-conditionals--арифметика-и-условия)
