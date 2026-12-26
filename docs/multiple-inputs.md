# Multiple inputs and /newenv / Несколько входных данных и /newenv

[English](#english) | [Русский](#русский)

---

## English

### 1. What counts as an input

An input is a name in your expression that the engine asks you for while the statement runs. The bot replies `<name> = ?` (or just `<name>` if the name already ends with `?`), and uses your next message as the value.

A name in the expression is prompted when either of these is true:

- it ends with `?`, such as `x?`, `prompt?` or `?`. This works for any length;
- it is a single ASCII letter, such as `a` or `b`.

The rule is about the name you use in the expression, not about the value you type. Typing `?` at the end of a value does nothing special.

Any other free name is not prompted. It stays a free variable. A name is also not prompted if it is already defined in the environment, or if a lambda in the same expression binds it.

### 2. Question-suffix names: the `?` goes on the name

```
plus x? y?
```

The bot asks for `x?` first, then `y?`, one at a time. After both answers, it prints the sum. Each answer is read as a lambda term, so `3` becomes Church three and `two` becomes Church two.

To store a prompt in a named value, put the `?` on the name you use in the expression:

```
x = prompt?
x
```

The first line is an assignment. Because the right-hand side uses the name `prompt?`, the bot asks `prompt? = ?`. Your reply is stored under `prompt?`. The `?` belongs to the name `prompt?`, not to the value you type, so `x` itself is not prompted.

Writing `x = ?` or `x = y?` with a plain name on the left does not change this rule. Only names that end with `?` or are single ASCII letters on the right-hand side are prompted.

### 3. Single-letter inputs

```
plus a b
```

The bot asks `a = ?`, then `b = ?`. The result is the sum. Only ASCII letters count. A single Cyrillic letter such as `а` is not prompted, so write a name like `x?` instead.

### 4. Sequential prompting

Inputs are asked in the order they appear in the expression, one per reply. You must answer each prompt before the statement runs. A message that starts with `/` is treated as a command, not an answer, so the prompt stays open.

### 5. Combining inputs in a single statement

You can put both inputs in one expression, or split them across statements using a name:

```
total = plus x? y?
total
```

The first line asks for `x?` and `y?`, then stores the result in `total`. The second line prints it.

Inputs are not kept between separate messages, except through a named result. A stored value only exists in the chat that asked for it, and an answer is only used for the statement that requested it.

### 6. Making a two-input program

Write a lambda that takes both values, then apply it to the inputs:

```
add2 = λa. λb. plus a b
add2 x? y?
```

The parameters `a` and `b` are bound by the lambda, so they are not prompted. `x?` and `y?` are prompted.

### 7. Defining a reusable command with /newenv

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

Input prompts work inside commands too. If a command's body uses a name ending with `?`, the bot asks for it when the command is called.

Deleting: `/newenv <name> = nil` removes the command in the current chat.

Notes:

- Commands are per chat. A command defined in one chat is not visible in another.
- Commands are only checked for syntax when defined. Runtime errors appear when the command is called.
- Commands are re-evaluated on each call, so a `coin` in the body is random each time.
- Expired commands are removed on the next lookup.

[Back to top](#top)

---

## Русский

### 1. Что считается входным данным

Входное данное это имя в выражении, которое движок запрашивает во время выполнения инструкции. Бот отвечает `<имя> = ?` (или просто `<имя>`, если имя уже заканчивается на `?`), и использует ваше следующее сообщение как значение.

Имя в выражении запрашивается, если выполняется одно из условий:

- оно заканчивается на `?`, например `x?`, `prompt?` или `?`. Любая длина подходит;
- это одна латинская буква, например `a` или `b`.

Правило относится к имени, которое вы используете в выражении, а не к значению, которое вы вводите. Знак `?` в конце введённого значения ничего не меняет.

Другое свободное имя не запрашивается и остаётся свободной переменной. Имя также не запрашивается, если оно уже есть в окружении или связано лямбдой в том же выражении.

### 2. Имена с суффиксом `?`: знак ставится на имя

```
plus x? y?
```

Бот спрашивает сначала `x?`, потом `y?`, по одному. После обоих ответов он выводит сумму. Каждый ответ читается как лямбда-терм, поэтому `3` становится числом Чёрча три, а `two` числом Чёрча два.

Чтобы сохранить запрос в именованное значение, поставьте `?` на имя, которое используете в выражении:

```
x = prompt?
x
```

Первая строка это присваивание. Так как в правой части используется имя `prompt?`, бот спрашивает `prompt? = ?`. Ваш ответ сохраняется под именем `prompt?`. Знак `?` относится к имени `prompt?`, а не к вводимому значению, поэтому сам `x` не запрашивается.

Запись `x = ?` или `x = y?` с простым именем слева не меняет это правило. Запрашиваются только имена в правой части, которые заканчиваются на `?`, или одиночные латинские буквы.

### 3. Однобуквенные входные данные

```
plus a b
```

Бот спрашивает `a = ?`, затем `b = ?`. Результат это сумма. Учитываются только латинские буквы. Одиночная кириллическая буква, например `а`, не запрашивается, поэтому используйте имя вида `x?`.

### 4. Последовательный запрос

Входные данные запрашиваются в порядке появления в выражении, по одному на ответ. Нужно ответить на каждый запрос до запуска инструкции. Сообщение, начинающееся с `/`, считается командой, а не ответом, поэтому запрос остаётся открытым.

### 5. Комбинирование входных данных в одной инструкции

Можно записать оба входа в одном выражении или разнести их по инструкциям с помощью имени:

```
total = plus x? y?
total
```

Первая строка запрашивает `x?` и `y?`, затем сохраняет результат в `total`. Вторая строка его выводит.

Входные данные не сохраняются между отдельными сообщениями, кроме именованного результата. Сохранённое значение существует только в чате, который его запросил, и ответ используется только для инструкции, которая его запросила.

### 6. Программа с двумя входными данными

Напишите лямбду, которая принимает оба значения, и примените её к входам:

```
add2 = λa. λb. plus a b
add2 x? y?
```

Параметры `a` и `b` связаны лямбдой, поэтому не запрашиваются. `x?` и `y?` запрашиваются.

### 7. Определение повторно используемой команды через /newenv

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

Запросы входных данных работают и внутри команд. Если тело команды использует имя, которое заканчивается на `?`, бот запросит его при вызове команды.

Удаление: `/newenv <имя> = nil` удаляет команду в текущем чате.

Заметки:

- Команды привязаны к чату. Команда, заданная в одном чате, не видна в другом.
- Команды проверяются на синтаксис только при определении. Ошибки выполнения появляются при вызове.
- Команда пересчитывается при каждом вызове, поэтому `coin` в теле каждый раз случайный.
- Истёкшие команды удаляются при следующем поиске.

[Наверх](#top)
