# String Concatenation (cat) and Timer (/timer) / Конкатенация строк (cat) и таймер (/timer)

[English](#english) | [Русский](#русский)

---

## English

This guide covers two commands: `cat`, which joins two values into one string, and `/timer`, which sends a message after a set number of minutes.

### 1. The cat command

`cat` is part of the `re` module. It takes two arguments and returns one string made by joining them with no space between them.

To use it, load the module first:

```
import re
cat hello world
```

`import re` adds `rmatch`, `ifmatch`, and `cat` to the environment. Without the import, `cat` is undefined.

How it works:

- Each argument is reduced to a value, then turned into text with the same formatter the engine uses for output.
- Words are kept as they are. Numerals are shown as their digit count, so `two` becomes `2` and `three` becomes `3`.
- The two texts are joined directly. No space or separator is added.

Examples (derived from the implementation, not run in the bot):

```
import re
cat hello world          // helloworld
cat two three            // 23
```

Arguments are split on spaces, so each one must be a single word or numeral. Check the output in a test before relying on it in a longer script.

Internally, the wrapper `cat` is `(λa. (λb. ((__cat a) b)))`. The primitive `__cat` is the one that performs the join. You normally call `cat`, not `__cat`.

### 2. The /timer command

`/timer <mins>` starts a timer for the number of minutes you give. The bot replies at once, then sends a second message when the time is up.

Usage:

```
/timer 10        // starts a 10 minute timer
/timer 1.5       // starts a 90 second timer
```

What you see:

- The bot replies `Timer set for 10 min.` straight away.
- After 10 minutes it sends `Time's up (10 min)!`.

Input rules:

- The number must be a non-negative number, digits with an optional single decimal point.
- Anything else (letters, negative numbers, two decimal points, or no number) returns `Usage: /timer 10`.

Limits to know about:

- The timer lives in the bot's memory. If the bot restarts before the time is up, the timer is lost and no message is sent.
- The timer is per chat. Each `/timer` call starts its own separate timer, so several can run at once.
- The time is stored as a number of minutes times 60 seconds. Very long timers are allowed but are lost on any restart, so keep them short.

---

## Русский

Этот раздел описывает две команды: `cat`, которая соединяет два значения в одну строку, и `/timer`, которая отправляет сообщение через заданное число минут.

### 1. Команда cat

`cat` входит в модуль `re`. Она принимает два аргумента и возвращает одну строку, склеенную без пробела между ними.

Чтобы её использовать, сначала загрузите модуль:

```
import re
cat hello world
```

`import re` добавляет в окружение `rmatch`, `ifmatch` и `cat`. Без импорта `cat` не определена.

Как это работает:

- Каждый аргумент сводится к значению, затем превращается в текст тем же форматировщиком, что и вывод движка.
- Слова сохраняются как есть. Числа выводятся числом цифр, поэтому `two` даёт `2`, а `three` даёт `3`.
- Два текста соединяются напрямую. Пробел или разделитель не добавляется.

Примеры (выведены из реализации, в боте не запускались):

```
import re
cat hello world          // helloworld
cat two three            // 23
```

Аргументы делятся по пробелам, поэтому каждый должен быть одним словом или числом. Проверяйте результат в тесте перед использованием в длинном скрипте.

Внутри обёртка `cat` задаётся как `(λa. (λb. ((__cat a) b)))`. Примитив `__cat` выполняет склейку. Обычно вызывают `cat`, а не `__cat`.

### 2. Команда /timer

`/timer <mins>` запускает таймер на заданное число минут. Бот сразу отвечает, а по истечении времени отправляет второе сообщение.

Использование:

```
/timer 10        // таймер на 10 минут
/timer 1.5       // таймер на 90 секунд
```

Что вы увидите:

- Бот сразу отвечает `Timer set for 10 min.`.
- Через 10 минут он отправляет `Time's up (10 min)!`.

Правила ввода:

- Число должно быть неотрицательным: цифры с необязательной одной десятичной точкой.
- Любой другой ввод (буквы, отрицательные числа, две точки или отсутствие числа) возвращает `Usage: /timer 10`.

Ограничения:

- Таймер хранится в памяти бота. Если бот перезапустится до окончания времени, таймер теряется и сообщение не отправляется.
- Таймеры привязаны к чату. Каждый вызов `/timer` запускает собственный таймер, поэтому может работать несколько одновременно.
- Время хранится как число минут, умноженное на 60 секунд. Очень длинные таймеры допустимы, но при любом перезапуске теряются, поэтому держите их короткими.

[Наверх](#string-concatenation-cat-and-timer-commands--конкатенация-строк-cat-и-таймер-timer)
