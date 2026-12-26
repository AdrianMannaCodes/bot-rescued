# Delays and Bounded Recursion / Задержки и ограниченная рекурсия

[English](#english) | [Русский](#русский)

---

## English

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

---

## Русский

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

[Наверх](#delays-and-bounded-recursion--задержки-и-ограниченная-рекурсия)
