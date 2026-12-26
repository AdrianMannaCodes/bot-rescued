# Multiple inputs and /newenv / Несколько входных данных и /newenv

[English](#english) | [Русский](#русский)

---

## English

### 1. What counts as an input

An input is a name that the engine asks for while a statement runs. The bot replies `<name> = ?` and uses your next message as the value. Two kinds of names are prompted:

- a name that ends with `?`, such as `x?` or `y?` (always prompted, any length);
- a single letter that passes `isalpha()`, such as `a` or `b` (Unicode letters are accepted).

Any other free name is not prompted. It stays a free variable.

A name is not prompted if it is already in the environment, or if a lambda in the same expression binds it.

### 2. Two inputs with question suffixes

```
plus x? y?
```

The bot asks for `x?` first, then `y?`, one at a time. After both answers, it prints the sum. Each answer is evaluated as a lambda term, so a number like `3` becomes Church three, and `two` becomes Church two.

### 3. Two single-letter inputs

```
plus a b
```

The bot asks `a = ?`, then `b = ?`. The result is the sum.

### 4. Sequential prompting

Inputs are asked in the order they are found in the expression, one per reply. You must answer each prompt before the statement runs. If you send a message that starts with `/`, it is treated as a command, not an answer, so the prompt stays open.

### 5. Combining inputs in a single statement

You can put both inputs in one expression, or spread them over statements with a name:

```
total = plus x? y?
total
```

The first line asks for `x?` and `y?`, then stores the result in `total`. The second line prints it.

Inputs are not stored between separate messages, except through a named result: the stored value only lives in the statement that asked for it.

### 6. Making a two-input program

Write a lambda that takes both values, then apply it to the inputs:

```
add2 = λa. λb. plus a b
add2 x? y?
```

The `λa. λb.` parameters are bound by the lambda, so `a` and `b` are not prompted here. `x?` and `y?` are prompted.

### 7. Defining a reusable command with /newenv

`/newenv` stores a command for one chat (a subcommunity chat or your own DM). Syntax:

```
/newenv <name> = <stmt1>; <stmt2>; ...
```

The name can start with `/` (the slash is removed). It must contain only ASCII letters and digits. Statements are separated by `;`. `import <module>` is allowed for built-in modules.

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

Deleting: `/newenv <name> = nil` removes the command in the current chat.

Notes:

- Commands are per chat. A command defined in one chat is not visible in another.
- Commands are only checked for syntax when defined. Runtime errors appear when the command is called.
- Commands are re-evaluated on each call, so a `coin` in the body is random each time.
- Expired commands are removed on the next lookup.

---

## Русский

### 1. Что считается входным данным

Входной данный это имя, которое движок спрашивает во время выполнения выражения. Бот отвечает `<имя> = ?` и использует ваш следующий текст как значение. Спрашиваются два вида имён:

- имя, заканчивающееся на `?`, например `x?` или `y?` (всегда спрашивается, любой длины);
- одна буква, проходящая `isalpha()`, например `a` или `b` (принимаются буквы Unicode).

Любое другое свободное имя не запрашивается и остаётся свободной переменной.

Имя не запрашивается, если оно уже есть в окружении или связано лямбдой в том же выражении.

### 2. Два входных данных с суффиксом `?`

```
plus x? y?
```

Бот спрашивает сначала `x?`, затем `y?`, по одному. После обоих ответов он печатает сумму. Каждый ответ вычисляется как лямбда-терм, поэтому `3` становится церковным три, а `two` — церковным два.

### 3. Два входных данных-буквы

```
plus a b
```

Бот спрашивает `a = ?`, затем `b = ?`. Результат сумма.

### 4. Последовательный запрос

Входные данные запрашиваются в порядке появления в выражении, по одному ответу за раз. Нужно ответить на каждый запрос до запуска выражения. Сообщение, начинающееся с `/`, считается командой, а не ответом, поэтому запрос остаётся активным.

### 5. Комбинирование входных в одном утверждении

Можно записать оба входа в одном выражении или разбить их по утверждениям с именем:

```
total = plus x? y?
total
```

Первая строка запрашивает `x?` и `y?`, затем сохраняет результат в `total`. Вторая строка его печатает.

Входные данные не сохраняются между отдельными сообщениями, кроме именованного результата: значение живёт только в выражении, которое его запросило.

### 6. Программа с двумя входами

Напишите лямбду, которая принимает оба значения, и примените её к входам:

```
add2 = λa. λb. plus a b
add2 x? y?
```

Параметры `λa. λb.` связываются лямбдой, поэтому `a` и `b` здесь не запрашиваются. `x?` и `y?` запрашиваются.

### 7. Определение повторно используемой команды через /newenv

`/newenv` сохраняет команду для одной беседы (подсообщества или ваш личный диалог с ботом). Синтаксис:

```
/newenv <имя> = <stmt1>; <stmt2>; ...
```

Имя может начинаться с `/` (слэш удаляется). Оно должно содержать только латинские буквы и цифры. Утверждения разделяются `;`. Для встроенных модулей разрешён `import <модуль>`.

После корректной команды бот спрашивает:

```
⏳ How many hours should <имя> live? (1–24)
```

Ответьте целым числом от 1 до 24. Команда сохраняется и истекает через указанное количество часов.

Пример:

```
/newenv /double = λx. plus x x
6                     // ответ на вопрос о часах
/double 3             // печатает 6
```

Вызов: отправьте имя команды и аргумент (необязательный). Если аргумент есть, бот применяет последний утверждение к нему. Для `name = rhs` он выполняет `name = (rhs arg)` и печатает `name`. Иначе выполняет `(last arg)`.

Удаление: `/newenv <имя> = nil` удаляет команду в текущей беседе.

Заметки:

- Команды закреплены за беседой. Команда, заданная в одной беседе, не видна в другой.
- Команды проверяются только по синтаксису при определении. Ошибки выполнения появляются при вызове.
- Команда перевычисляется при каждом вызове, поэтому `coin` в теле каждый раз случайный.
- Истёкшие команды удаляются при следующем поиске.

[Наверх](#множественные-входы-и-newenv--несколько-входных-данных-и-newenv)
