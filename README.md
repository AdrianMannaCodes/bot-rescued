# bot-rescued

[English](#english) | [Русский](#russian) | [Table of contents (EN)](#en-toc) | [Оглавление (RU)](#ru-toc)

<a id="top"></a>

---

<a id="english"></a>

# English

[Русский версия ↓](#russian)

<a id="en-toc"></a>

## Table of contents

1. [Overview](#en-overview)
2. [Repository layout](#en-layout)
3. [Vklambda in the bot](#en-vklambda)
4. [Commands](#en-commands)
5. [Custom environments (/newenv)](#en-newenv)
6. [Where evaluation happens](#en-eval)
7. [Syntax and reduction rules](#en-syntax)
8. [Church numerals, booleans, Peano and bijective quirks](#en-church)
9. [Limitations](#en-limits)
10. [Examples](#en-examples)
11. [Setup](#en-setup)

<a id="en-overview"></a>

## 1. Overview

Vklambda is a lambda calculus interpreter that runs inside a VK (vk.com) community bot built with the vkbottle library. Users type lambda calculus expressions or statements into a VK chat and the bot replies with the normalized result.

The bot logic lives in `MyTool/handlers/start.py`. The evaluator itself (`module`, providing `parse`, `evaluate`, `run_source`, `normalize_lambda`, `build_default_env`, `BUILTIN_MODULES` and `LambdaCalculusError`) is imported from a folder named `Lambda Calculus` on the host machine, not from this repository. See the note in section 7.

<a id="en-layout"></a>

## 2. Repository layout

- `MyTool/main.py`: bot entry point. Creates the vkbottle `Bot`, registers handlers from `handlers/start.py`, `handlers/echo.py`, `handlers/states.py`, `handlers/states2.py` and `keyboards/project.py`, then runs polling. Note that `main.py` imports `config`, which is not committed.
- `MyTool/handlers/start.py`: all Vklambda chat logic (commands, `/newenv`, pending inputs, custom environments).
- `MyTool/apex.py`: standalone vkbottle bot with simple text handlers (greet, dice roll, passcode, word-count responses).
- `MyTool/bot_text.py`: static reply strings. Its help text lists the commands `start, help, echo, start2, weather, lambda`.
- `MyTool/keyboards/`, `MyTool/handlers/states*.py`, `MyTool/utils/logger.py`: supporting bot modules.
- `bot.xcodeproj/`: Xcode project folder.

<a id="en-vklambda"></a>

## 3. Vklambda in the bot

A message is treated as Vklambda code when all of the following hold:

- The sender is a human user (positive VK user id).
- The text is not a slash command, after normalization, and does not start with `/`.
- The first statement parses. A statement counts as lambda code if it is `env`, `coin`, starts with `import `, or contains one of `(`, `)`, `λ`, `=`, `;`, and then parses successfully.

You can write the lambda symbol as `λ` or as a backslash (the normalizer converts input before parsing).

The bot replies with the output of each `print`-style result, joined by new lines. If the input was normalized and had no `;`, the reply shows the normalized form followed by an arrow and the result. Output `(no output)` means the program produced no results. Runtime errors are returned as `Error: <message>`.

<a id="en-commands"></a>

## 4. Commands

| Input | Behavior |
|---|---|
| Any lambda expression or statements (e.g. `(\x. x) y`) | Evaluates and replies with the result. |
| `/newenv <name> = <stmt1>; <stmt2>; ...` | Creates a custom command (see section 5). |
| `/newenv <name> nil` | Deletes the custom command `<name>` in this chat or DM. |
| `<name>` or `<name> <argument>` | Runs a custom command created with `/newenv`. The argument is appended as an application to the last statement. |
| `env` | Recognized as Vklambda input (lists or prints the environment, depending on the core). |
| `coin` | Recognized as Vklambda input (core-defined builtin). |
| `import <module>` | Recognized as Vklambda input. Only names in the core's `BUILTIN_MODULES` are accepted. |
| Reply to a prompt `<var> = ?` | If the evaluator asks for an input variable, your next plain message (not starting with `/`) supplies its value. |

Note: `/newenv` and custom command matching only run in allowed contexts (see section 5).

<a id="en-newenv"></a>

## 5. Custom environments (/newenv)

Syntax:

```
/newenv <name_or_/name> = <stmt1>; <stmt2>; ...
```

The bot then asks:

```
⏳ How many hours should <name> live? (1–24)
```

Reply with a whole number from 1 to 24. The bot confirms with `✅ Saved <name> for <N>h (in this subcommunity)` or `(in your DM)`.

Rules verified in `start.py`:

- Allowed contexts: any human user in a VK subcommunity chat (peer id above 2000000000), or the user in their own private DM (peer id equals user id). Bots (negative user ids) are blocked.
- Name: letters and digits only, ASCII, optionally with a leading `/`. Names are lowercased. Invalid names return `Error: Command name must be letters/digits (with optional leading '/').`
- Each statement is parsed when you save it. `import <name>` is allowed only if the name is in `BUILTIN_MODULES`. Parse errors return `Error in expression: <message>`.
- Hours are validated after you send them. Non-integers get `Please enter a whole number of hours from 1 to 24.`, and out-of-range values get `Hours must be between 1 and 24.`
- Expiry: entries are purged lazily when the bot next checks them. A command is invalid after `hours * 3600` seconds from saving.
- Scope: definitions are stored per (chat, name). A command created in one chat is not visible in another.
- Storage: definitions are kept in memory (`CUSTOM_ENV`, `PENDING_NEWENV`, `PENDING_LC`). A bot restart clears all of them.
- Deleting: `/newenv <name> nil` removes the entry immediately.

When a custom command runs, its stored definitions are loaded as extra environment bindings. Only definitions without `;` are pre-bound this way. The stored body is then executed with the argument appended.

<a id="en-eval"></a>

## 6. Where evaluation happens

- `_eval_vk_lambda(raw_code, preset_inputs, peer_id, extra_defs)`: normalizes the code, builds the default environment, preloads extra definitions and inputs, runs `module.run_source`, and formats the output.
- If the evaluator requests an input variable, the bot stores the pending state in `PENDING_LC[peer_id]` and asks `<var> = ?`. The next message from the same chat supplies the value.
- A pending input is cleared on success or on error.

<a id="en-syntax"></a>

## 7. Syntax and reduction rules

Important: the syntax, reduction strategy, and builtins are defined in the `Lambda Calculus` core module, which is not in this repository. The rules below are the parts this repo confirms. Anything else must be checked against that core module.

Confirmed from `start.py`:

- Statements are separated by `;`.
- A statement may be an assignment `name = expr`. The right-hand side is parsed as an expression.
- A line may contain a comment starting with `//`. Comments are stripped before the first statement is checked.
- Expressions wrapped in parentheses such as `(... )` are treated as expressions, not assignments.
- Command bodies are re-joined with `; ` before storage.
- Application of a command to an argument appends `(<last statement> <argument>)`. If the last statement is an assignment, the argument is applied to the right-hand side and the variable is re-emitted on its own line.

Not verified from this repository (check the core): abstraction syntax details, reduction order (normal order, call-by-name, or other), reduction limits, and the exact output format of each statement.

<a id="en-church"></a>

## 8. Church numerals, booleans, Peano and bijective quirks

This repository does not contain the definitions of Church numerals, booleans, Peano arithmetic, or the bijective binary encoding. The bot's help text (`bot_text.py`) only lists command names. To document these properly, the core module's builtin definitions and examples are needed.

What is reliably known from the bot code: numeric and boolean values are whatever the core's `build_default_env()` provides. Users can bind their own values with `/newenv` or with `=` statements.

<a id="en-limits"></a>

## 9. Limitations

Confirmed from the bot code:

- Custom definitions are in-memory only and are lost on restart.
- Custom definitions expire after 1 to 24 hours.
- Custom definitions are scoped to a single chat or DM.
- Bots cannot use Vklambda (`user_id <= 0` is rejected).
- Only names in `BUILTIN_MODULES` can be imported.
- `/newenv` names must be ASCII letters and digits.
- Definitions with `;` are not pre-bound into the environment for custom commands (only single-statement definitions are).
- The bot does not have a timeout on the evaluator in the code shown here. Long or non-terminating reductions depend on the core.

Not verified: division, arithmetic support, and memory management in the core. These are unknown from this repo.

<a id="en-examples"></a>

## 10. Examples

These examples show the bot's command flow. The lambda expressions themselves depend on the core's syntax, so treat them as templates.

Create a custom command in your DM for 2 hours:

```
/newenv /twice = twice = \f. \x. f (f x)
```

Then answer `2` when the bot asks for the lifetime.

Use it:

```
twice succ
```

Delete it:

```
/newenv twice nil
```

Save a multi-statement command (note: it is not pre-bound into the environment for other custom commands, but it still runs when called):

```
/newenv demo = id = \x. x; id a
```

<a id="en-setup"></a>

## 11. Setup

The bot reads a token from `.env` (`myToken` in `start.py` / `main.py`). `main.py` imports `config.myToken`, which is not committed. The committed `MyTool/.env` file contains secret values, so consider rotating the token and moving that file out of version control. Do not paste tokens into issues or READMEs.

Install dependencies (vkbottle, python-dotenv), place the `Lambda Calculus` core module at `~/Desktop/Lambda Calculus` (or on `sys.path`), and run:

```
cd MyTool
python main.py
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
3. [Vklambda в боте](#ru-vklambda)
4. [Команды](#ru-commands)
5. [Пользовательские окружения (/newenv)](#ru-newenv)
6. [Где выполняется вычисление](#ru-eval)
7. [Синтаксис и правила редукции](#ru-syntax)
8. [Числа Чёрча, булевы значения, Пеано и биективные особенности](#ru-church)
9. [Ограничения](#ru-limits)
10. [Примеры](#ru-examples)
11. [Настройка](#ru-setup)

<a id="ru-overview"></a>

## 1. Обзор

Vklambda это интерпретатор лямбда-исчисления, работающий внутри бота сообщества ВКонтакте, написанного на библиотеке vkbottle. Пользователи пишут в чат выражения или инструкции лямбда-исчисления, а бот отвечает нормализованным результатом.

Логика бота находится в `MyTool/handlers/start.py`. Сам вычислитель (`module`, предоставляющий `parse`, `evaluate`, `run_source`, `normalize_lambda`, `build_default_env`, `BUILTIN_MODULES` и `LambdaCalculusError`) импортируется из папки `Lambda Calculus` на машине разработчика, а не из этого репозитория. См. примечание в разделе 7.

<a id="ru-layout"></a>

## 2. Структура репозитория

- `MyTool/main.py`: точка входа бота. Создаёт `Bot`, регистрирует обработчики из `handlers/start.py`, `handlers/echo.py`, `handlers/states.py`, `handlers/states2.py` и `keyboards/project.py`, затем запускает опрос. `main.py` импортирует `config`, которого нет в репозитории.
- `MyTool/handlers/start.py`: вся логика Vklambda в чате (команды, `/newenv`, ожидание ввода, пользовательские окружения).
- `MyTool/apex.py`: отдельный бот с простыми обработчиками текста.
- `MyTool/bot_text.py`: статические строки ответов. Справка перечисляет команды `start, help, echo, start2, weather, lambda`.
- `MyTool/keyboards/`, `MyTool/handlers/states*.py`, `MyTool/utils/logger.py`: вспомогательные модули.
- `bot.xcodeproj/`: папка проекта Xcode.

<a id="ru-vklambda"></a>

## 3. Vklambda в боте

Сообщение считается кодом Vklambda, если выполнены все условия:

- Отправитель человек (положительный id пользователя VK).
- Текст не является командой, начинающейся с `/`.
- Первая инструкция разбирается парсером. Инструкция считается лямбда-кодом, если это `env`, `coin`, начинается с `import `, либо содержит один из символов `(`, `)`, `λ`, `=`, `;` и успешно разбирается.

Лямбду можно записать символом `λ` или обратной косой чертой (нормализатор преобразует ввод перед разбором).

Бот отвечает результатами, разделёнными переносами строк. Если ввод был нормализован и в нём нет `;`, ответ показывает нормализованную форму, стрелку и результат. Надпись `(no output)` означает отсутствие результатов. Ошибки выполнения возвращаются как `Error: <сообщение>`.

<a id="ru-commands"></a>

## 4. Команды

| Ввод | Поведение |
|---|---|
| Любое выражение или инструкции (например `(\x. x) y`) | Вычисляет и отвечает результатом. |
| `/newenv <имя> = <инструкция1>; <инструкция2>; ...` | Создаёт пользовательскую команду (раздел 5). |
| `/newenv <имя> nil` | Удаляет команду `<имя>` в этом чате или ЛС. |
| `<имя>` или `<имя> <аргумент>` | Запускает команду, созданную через `/newenv`. Аргумент применяется к последней инструкции. |
| `env` | Распознаётся как ввод Vklambda (поведение задаёт ядро). |
| `coin` | Распознаётся как ввод Vklambda (встроенное значение ядра). |
| `import <модуль>` | Распознаётся как ввод Vklambda. Принимаются только имена из `BUILTIN_MODULES` ядра. |
| Ответ на запрос `<переменная> = ?` | Если вычислитель просит значение переменной, следующее сообщение (не начинающееся с `/`) задаёт её значение. |

Примечание: `/newenv` и сопоставление пользовательских команд работают только в разрешённых контекстах (раздел 5).

<a id="ru-newenv"></a>

## 5. Пользовательские окружения (/newenv)

Синтаксис:

```
/newenv <имя_или_/имя> = <инструкция1>; <инструкция2>; ...
```

Бот спросит:

```
⏳ How many hours should <имя> live? (1–24)
```

Ответьте целым числом от 1 до 24. Бот подтвердит: `✅ Saved <имя> for <N>h (in this subcommunity)` или `(in your DM)`.

Правила, проверенные в `start.py`:

- Разрешённые контексты: любой человек в чате сообщества ВК (peer id больше 2000000000) или пользователь в личных сообщениях с ботом (peer id равен user id). Боты (отрицательный user id) заблокированы.
- Имя: только латинские буквы и цифры, опционально с ведущим `/`. Имена приводятся к нижнему регистру. Неверное имя даёт `Error: Command name must be letters/digits (with optional leading '/').`
- Каждая инструкция разбирается при сохранении. `import <имя>` разрешён только для имён из `BUILTIN_MODULES`. Ошибки разбора дают `Error in expression: <сообщение>`.
- Срок проверяется после ответа. Нецелое значение даёт `Please enter a whole number of hours from 1 to 24.`, значение вне диапазона даёт `Hours must be between 1 and 24.`
- Срок действия: записи очищаются при следующей проверке. Команда перестаёт работать через `часы * 3600` секунд после сохранения.
- Область видимости: определения хранятся для пары (чат, имя). Команда из одного чата не видна в другом.
- Хранение: определения хранятся в памяти (`CUSTOM_ENV`, `PENDING_NEWENV`, `PENDING_LC`). Перезапуск бота очищает всё.
- Удаление: `/newenv <имя> nil` удаляет запись сразу.

При запуске пользовательской команды её определения добавляются как дополнительные привязки окружения. Заранее привязываются только определения без `;`. Затем выполняется сохранённое тело команды с добавленным аргументом.

<a id="ru-eval"></a>

## 6. Где выполняется вычисление

- `_eval_vk_lambda(raw_code, preset_inputs, peer_id, extra_defs)`: нормализует код, создаёт окружение по умолчанию, предзагружает дополнительные определения и входные данные, вызывает `module.run_source` и форматирует вывод.
- Если вычислитель запрашивает входную переменную, бот сохраняет состояние в `PENDING_LC[peer_id]` и спрашивает `<переменная> = ?`. Следующее сообщение из того же чата задаёт значение.
- Ожидание ввода сбрасывается при успехе или ошибке.

<a id="ru-syntax"></a>

## 7. Синтаксис и правила редукции

Важно: синтаксис, стратегия редукции и встроенные функции определены в ядре `Lambda Calculus`, которого нет в этом репозитории. Ниже перечислено только то, что подтверждает этот репозиторий.

Подтверждено по `start.py`:

- Инструкции разделяются `;`.
- Инструкция может быть присваиванием `имя = выражение`. Правая часть разбирается как выражение.
- Строка может содержать комментарий, начинающийся с `//`. Комментарии удаляются перед проверкой первой инструкции.
- Выражения в скобках, например `(... )`, считаются выражениями, а не присваиваниями.
- Тело команды перед сохранением склеивается через `; `.
- Применение команды к аргументу добавляет `(<последняя инструкция> <аргумент>)`. Если последняя инструкция является присваиванием, аргумент применяется к правой части, а переменная выводится отдельной строкой.

Не проверено по этому репозиторию (сверяйтесь с ядром): детали синтаксиса абстракций, порядок редукции (нормальный, по имени или иной), лимиты редукции и точный формат вывода каждой инструкции.

<a id="ru-church"></a>

## 8. Числа Чёрча, булевы значения, Пеано и биективные особенности

В этом репозитории нет определений чисел Чёрча, булевых значений, арифметики Пеано или биективного двоичного кодирования. Текст справки бота (`bot_text.py`) перечисляет только имена команд. Чтобы описать их корректно, нужны встроенные определения и примеры из модуля ядра.

Из кода бота надёжно известно: числовые и логические значения определяются тем, что предоставляет `build_default_env()` ядра. Пользователи могут задавать свои значения через `/newenv` или инструкции с `=`.

<a id="ru-limits"></a>

## 9. Ограничения

Подтверждено кодом бота:

- Пользовательские определения хранятся только в памяти и теряются при перезапуске.
- Пользовательские определения истекают через от 1 до 24 часов.
- Определения привязаны к одному чату или ЛС.
- Боты не могут использовать Vklambda (`user_id <= 0` отклоняется).
- Импортировать можно только имена из `BUILTIN_MODULES`.
- Имена для `/newenv` должны состоять из латинских букв и цифр.
- Определения с `;` не привязываются заранее к окружению пользовательских команд (только однoинструкционные).
- В показанном здесь коде нет тайм-аута вычислителя. Долгие или незавершающиеся редукции зависят от ядра.

Не проверено: поддержка деления, арифметики и управление памятью в ядре. По этому репозиторию это неизвестно.

<a id="ru-examples"></a>

## 10. Примеры

Эти примеры показывают порядок работы команд бота. Сами лямбда-выражения зависят от синтаксиса ядра, поэтому считайте их шаблонами.

Создать пользовательскую команду в ЛС на 2 часа:

```
/newenv /twice = twice = \f. \x. f (f x)
```

Затем ответьте `2`, когда бот спросит срок.

Использовать:

```
twice succ
```

Удалить:

```
/newenv twice nil
```

<a id="ru-setup"></a>

## 11. Настройка

Бот читает токен из `.env` (`myToken`). `main.py` импортирует `config.myToken`, которого нет в репозитории. Закоммиченный файл `MyTool/.env` содержит секретные значения, поэтому рассмотрите перевыпуск токена и вынос этого файла из систем контроля версий. Не вставляйте токены в issues или README.

Установите зависимости (vkbottle, python-dotenv), разместите модуль ядра `Lambda Calculus` в `~/Desktop/Lambda Calculus` (или в `sys.path`) и запустите:

```
cd MyTool
python main.py
```

[Наверх](#top)
