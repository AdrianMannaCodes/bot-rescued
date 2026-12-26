# Multiple inputs and /newenv / Несколько входных данных и /newenv

[English](#english) | [Русский](#русский)

---

## English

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

## Русский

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
