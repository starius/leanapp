"""Original bilingual Lean 4 reading course. Run with --lean for its companion.

The other languages and the UI are merged by the shared reader build.
Every excerpt below goes into the companion, apart from one marked goal
view. Keep identifiers stable because notebooks refer to them.
"""
import argparse
import copy
import json


CHAPTERS = []
INVENTORY = []
COMPANION = []


def t(en, ru):
    return dict(en=en, ru=ru)


def chapter(key, title, summary, icon, optional=False):
    row = dict(id=key, title=title, summary=summary, icon=icon, lessons=[])
    if optional:
        row['optional'] = True
    CHAPTERS.append(row)


def term(key, symbol, title, meaning, example, explanation):
    INVENTORY.append(dict(id=key, symbol=symbol, title=title, short=meaning,
                          body=meaning, example=example, explanation=explanation))


def option(label, feedback):
    return dict(text=t(label, label) if isinstance(label, str) else label, feedback=feedback)


def read(question, idea, step, right, wrong, other):
    return dict(id='read', kind='choice', direction='interpret', question=question,
                options=[right, wrong, other], correct=0, hints=[idea, step, right['feedback']])


def choose(question, idea, step, right, wrong, other):
    answer = right['text']['en']
    return dict(id='choose-code', kind='code-choice', direction='compose', question=question,
                options=[right, wrong, other], correct=0,
                hints=[idea, step, t(f'Choose this form.\n`{answer}`', f'Подходит такая запись.\n`{answer}`')])


def fill(question, template, answer, idea, step, feedback, palette=()):
    return dict(id='fill', kind='fill', direction='complete', question=question,
                template=template, accepted=[answer], palette=list(palette), feedback=feedback,
                incorrect=step, hints=[idea, step, t(f'Enter `{answer}`.', f'Впишите `{answer}`.')])


def lesson(key, title, terms, body, code, *exercises, visual=None, check='',
           independent=False, goal=False):
    row = dict(id=key, title=title, terms=terms.split(), body=body, code=code,
               exercises=list(exercises), visual=visual)
    if independent:
        row['independent'] = True
    CHAPTERS[-1]['lessons'].append(row)
    source = code if not goal else '\n'.join('-- ' + line for line in code.splitlines())
    # Module imports must precede the namespace. The showcase uses the same import.
    source = source.removeprefix('import Std\n')
    COMPANION.append(f'-- {key}\n{source}\n{check}'.strip())


chapter('first', t('Values and types', 'Значения и типы'),
        t('Start with arithmetic. Learn to distinguish a value, its type and its name.',
          'Начнём с арифметики. Научимся различать значение, его тип и имя.'), 'book')

term('type', ':', t('Type annotation', 'Указание типа'),
     t('Read `x : A` as “x has type A”. The type tells you what kind of value fits here.',
       'Читайте `x : A` как «x имеет тип A». Тип определяет, какие значения здесь допустимы.'),
     '#check (5 : Nat)', t('The parentheses keep the type annotation with the number.',
                           'Скобки объединяют число и указание его типа.'))
term('nat', 'Nat', t('Natural numbers', 'Натуральные числа'),
     t('In Lean, the natural numbers start at zero and have no upper bound. Subtraction stops at zero.',
       'В Lean натуральные числа начинаются с нуля и не ограничены сверху. При вычитании результат не опускается ниже нуля.'),
     '#eval (2 : Nat) - 9', t('The result is zero.', 'Получаем ноль.'))
term('check', '#check', t('Inspect a type', 'Узнать тип'),
     t('Ask Lean to display an expression with its inferred type. A well-formed claim can be false.',
       'Команда показывает выражение и тип, который вывел Lean. Корректно записанное утверждение может быть ложным.'),
     '#check (2 + 3)', t('Look for `Nat` after the colon in the output.', 'В ответе после двоеточия стоит `Nat`.'))
lesson('types', t('What kind of thing is five?', 'К какому типу относится пятёрка?'), 'type nat check',
       t('You only need basic arithmetic to start. Lean lets us write calculations and also state what we want to prove about them. First, read a calculation.\n\nAn expression such as `2 + 3` has a type. Its type here is `Nat`, the natural numbers starting at zero. The command `#check 5` reports `5 : Nat`. Read the colon as “has type”.',
         'Для начала достаточно знать арифметику. В Lean можно записывать вычисления и доказывать утверждения о них. Сначала прочитаем вычисление.\n\nУ выражения вроде `2 + 3` есть тип. Здесь это `Nat` — натуральные числа начиная с нуля. Команда `#check 5` сообщает `5 : Nat`. Двоеточие читается как «имеет тип».'),
       '#check (4 + 3)',
       read(t('Which type will Lean report for this sum?', 'Какой тип укажет Lean для этой суммы?'),
            t('Separate the kind of value from the value itself.', 'Различайте само значение и его тип.'),
            t('The sum belongs to the same number system as `5`.', 'Сумма относится к тому же виду чисел, что и `5`.'),
            option('Nat', t('Both summands are natural numbers. The sum also has type `Nat`.', 'Оба слагаемых натуральные. Сумма тоже имеет тип `Nat`.')),
            option('7', t('Seven is the value you get by adding. The question asks for its type.', 'Семь — значение суммы. Вопрос о её типе.')),
            option('#check', t('This is the command asking Lean for the type.', 'Это команда, которая запрашивает тип.'))),
       check='example : Nat := 4 + 3')

term('eval', '#eval', t('Evaluate', 'Вычислить'),
     t('Run a computation and show the result, when Lean can execute and display it.',
       'Команда запускает вычисление и показывает результат, если Lean умеет его вычислить и отобразить.'),
     '#eval 3 + 6', t('This displays `9`.', 'Будет выведено `9`.'))
lesson('evaluate', t('Ask for the value', 'Узнаём значение'), 'eval check nat',
       t('To see the answer to a calculation, write `#eval` before it. For example, `#eval 4 + 1` prints `5`. The two lines below ask different questions about one expression. Lean reads the commands from top to bottom.',
         'Чтобы увидеть результат вычисления, напишите перед выражением `#eval`. Например, `#eval 4 + 1` выводит `5`. Две строки ниже задают разные вопросы об одном выражении. Lean читает команды сверху вниз.'),
       '#check (8 + 2)\n#eval 8 + 2',
       read(t('What does the second line print?', 'Что выведет вторая строка?'),
            t('Find the command at the start of that line.', 'Найдите команду в начале этой строки.'),
            t('Do the addition after `#eval`.', 'Выполните сложение после `#eval`.'),
            option('10', t('Evaluation adds eight and two and displays ten.', 'При вычислении складываем восемь и два и получаем десять.')),
            option('Nat', t('The first line asks for the type. The second asks for the value.', 'Первая строка запрашивает тип, а вторая — значение.')),
            option('8', t('The expression continues through `+ 2`.', 'В выражение входит и `+ 2`.'))),
       choose(t('Which command asks for the type of the whole sum?', 'Какая команда запрашивает тип всей суммы?'),
              t('Choose the command for type information.', 'Нужна команда для получения информации о типе.'),
              t('Keep both summands inside the parentheses.', 'Оставьте оба слагаемых внутри скобок.'),
              option('#check (6 + 1)', t('This inspects the type of `6 + 1`.', 'Так мы узнаём тип `6 + 1`.')),
              option('#eval 6 + 1', t('This computes seven.', 'Так мы вычислим семь.')),
              option('#check 6', t('Only the first number is being inspected.', 'Здесь запрашивается тип только первого числа.'))),
       check='#guard 8 + 2 == 10')

term('def', 'def', t('Definition', 'Определение'),
     t('A definition gives a name to a term. The part after `:=` supplies its meaning.',
       'Определение даёт имя терму. Часть после `:=` задаёт его смысл.'),
     'def width : Nat := 8', t('Use the name `width` for the number eight.', 'Имя `width` обозначает число восемь.'))
lesson('definition', t('Give a value a name', 'Даём значению имя'), 'def type eval',
       t('In `def seats : Nat := 6`, `def` introduces a name, `seats`. The single colon announces its type. The two characters `:=` introduce the value. In later expressions you can read `seats + 1` as `6 + 1`. Lean names are case-sensitive.',
         'В записи `def seats : Nat := 6` слово `def` вводит имя `seats`. Одиночное двоеточие указывает на тип. За двумя знаками `:=` идёт значение. Далее `seats + 1` можно читать как `6 + 1`. В именах Lean важен регистр букв.'),
       'def seats : Nat := 6\ndef guests : Nat := seats + 2\n#eval guests',
       read(t('What value does `guests` name?', 'Какое значение обозначает `guests`?'),
            t('Follow the definitions in order.', 'Прочитайте определения по порядку.'),
            t('Replace `seats` by its value in the second line.', 'Во второй строке подставьте значение вместо `seats`.'),
            option('8', t('The body of `guests` becomes `6 + 2`, which is eight.', 'Тело определения `guests` превращается в `6 + 2`, то есть восемь.')),
            option('6', t('That is the value of `seats` alone.', 'Шесть — значение `seats` до прибавления двух.')),
            option('Nat', t('Both names have this type. Look after `:=` for the value.', 'Оба имени имеют этот тип. Значение ищите после `:=`.'))),
       fill(t('Insert the two characters that introduce the value.', 'Вставьте два знака перед значением.'),
            'def rows : Nat ___ 3', ':=',
            t('The type is already present.', 'Тип уже указан.'),
            t('Use the same separator as before `6` in the first line.', 'Нужен тот же разделитель, что перед `6` в первой строке.'),
            t('After `:=` comes the body of the definition.', 'После `:=` идёт тело определения.')),
       check='#guard guests == 8')

term('int', 'Int', t('Integers', 'Целые числа'),
     t('The integers include positive and negative whole numbers and zero. A type annotation can determine how subtraction works.',
       'Целые числа включают положительные и отрицательные целые числа и ноль. От указания типа может зависеть смысл вычитания.'),
     '#eval (2 : Int) - 9', t('Here the result is `-7`.', 'Здесь результат равен `-7`.'))
lesson('subtraction', t('When subtraction reaches zero', 'Когда вычитание доходит до нуля'), 'nat int type',
       t('Parentheses can keep a number together with its type. With `Nat`, subtracting more than you have gives zero. With `Int` you can go below zero. For example, `(2 : Nat) - 5` gives `0` and `(2 : Int) - 5` gives `-3`. The same symbol can mean different operations depending on the types.',
         'Скобки позволяют объединить число с его типом. Для `Nat` вычитание большего числа из меньшего даёт ноль. С `Int` можно уйти ниже нуля. Например, `(2 : Nat) - 5` даёт `0`, а `(2 : Int) - 5` даёт `-3`. Смысл одного и того же знака может зависеть от типов.'),
       '#eval (3 : Nat) - 4\n#eval (3 : Int) - 4',
       read(t('Which values appear in order?', 'Какие значения появятся по порядку?'),
            t('Read each type before subtracting.', 'Перед вычитанием прочитайте каждый тип.'),
            t('Only the second number system includes negative results.', 'Только вторая система чисел допускает отрицательные результаты.'),
            option('0, -1', t('Natural subtraction stops at zero. Integer subtraction gives minus one.', 'При вычитании в натуральных числах результат не опускается ниже нуля. В целых получается минус один.')),
            option('-1, -1', t('The first line uses natural numbers, which exclude minus one.', 'В первой строке используются натуральные числа. Минус один к ним не относится.')),
            option('0, 0', t('The second line permits a negative answer.', 'Во второй строке допустим отрицательный ответ.'))),
       fill(t('Write the three-letter type from the example that gives a negative result.', 'Напишите название типа из трёх букв, с которым получится отрицательный результат.'),
            '#eval (1 : ___) - 6', 'Int',
            t('Ask which type includes minus five.', 'Какой тип включает минус пять?'),
            t('Copy the type name from the second line, including its capital letter.', 'Скопируйте название типа из второй строки, сохранив заглавную букву.'),
            t('With `Int` the result is `-5`.', 'Для `Int` результат равен `-5`.')),
       check='#guard (3 : Nat) - 4 == 0\n#guard (3 : Int) - 4 == -1')

term('bool', 'Bool', t('Boolean data', 'Логические значения'),
     t('A `Bool` is a value with two possibilities, `true` and `false`. It can control a computation.',
       'У типа `Bool` два значения, `true` и `false`. Такое значение может управлять вычислением.'),
     'def busy : Bool := false', t('The flag `busy` is off.', 'Флаг `busy` выключен.'))
term('if', 'if', t('Conditional expression', 'Условное выражение'),
     t('When the condition holds, use the `then` branch. Otherwise use `else`. Both branches need a common result type.',
       'Если условие выполнено, берём ветвь `then`, иначе — `else`. Обеим ветвям нужен общий тип результата.'),
     '#eval if true then 2 else 7', t('The first branch gives two.', 'Первая ветвь даёт два.'))
lesson('branches', t('Choose a branch', 'Выбираем ветвь'), 'bool if def',
       t('A switch can be on or off. Lean represents this with the type `Bool` and its two values `true` and `false`. In `if true then 4 else 9` the first branch wins, giving `4`. If the condition is `false`, use the branch after `else`. Both branches here give numbers.',
         'Переключатель бывает включён или выключен. В Lean для этого есть тип `Bool` с двумя значениями `true` и `false`. В `if true then 4 else 9` выбирается первая ветвь, получается `4`. При условии `false` берите ветвь после `else`. Здесь обе ветви дают числа.'),
       'def full : Bool := false\n#eval if full then 0 else 3',
       read(t('How many free seats does this display?', 'Сколько свободных мест покажет программа?'),
            t('Find the value of the switch first.', 'Сначала найдите значение переключателя.'),
            t('For `false`, follow the branch after `else`.', 'При `false` следуйте в ветвь после `else`.'),
            option('3', t('The flag is off, so the expression selects three.', 'Флаг выключен, поэтому выражение выбирает три.')),
            option('0', t('Zero is selected only when `full` is true.', 'Ноль выбирается только при истинном `full`.')),
            option('false', t('That is the condition. The result comes from a number branch.', 'Это значение условия. Результат берётся из одной из числовых ветвей.'))),
       choose(t('Show one when `full` is true and two otherwise.', 'Покажите один, когда `full` истинно, и два в противном случае.'),
              t('Treat the condition as a switch.', 'Представьте условие как переключатель.'),
              t('The value for the on position follows `then`.', 'Значение для включённого состояния идёт после `then`.'),
              option('#eval if full then 1 else 2', t('The two branches match the two cases.', 'Обе ветви соответствуют заданным случаям.')),
              option('#eval if full then 2 else 1', t('The branches are reversed.', 'Ветви поменялись местами.')),
              option('#eval if full then 1 else 1', t('This gives one even when the flag is off.', 'Здесь единица получится и при выключенном флаге.'))),
       check='#guard (if full then 0 else 3) == 3')




chapter('functions', t('Follow a function call', 'Следим за вызовом функции'),
        t('Read parameters, group calls and follow a local name through a calculation.',
          'Прочитаем параметры, расставим скобки и проследим за локальным именем в вычислении.'), 'arrows')

term('binder', '(x : A)', t('Binder', 'Связывание имени'),
     t('A binder introduces a name for use within a particular region, its scope. Check where that region ends.',
       'Связывание вводит имя для некоторой части кода — области видимости. Проверьте, где она заканчивается.'),
     'def twice (x : Nat) := x + x', t('Both uses of `x` refer to the same input.', 'Оба вхождения `x` обозначают один вход.'))
term('application', 'f x', t('Function application', 'Применение функции'),
     t('The function comes first. Put a space before each argument. A grouped expression can supply one argument.',
       'Сначала идёт функция. Перед каждым аргументом ставится пробел. Выражение в скобках может быть одним аргументом.'),
     '#eval Nat.succ (1 + 2)', t('The successor function adds one to the sum, giving four.', 'Функция следующего числа прибавляет к сумме единицу и даёт четыре.'))
lesson('parameter', t('A name for the input', 'Имя для входного значения'), 'binder application def',
       t('A function turns an input into a result. In the first line `(n : Nat)` names the input and the final `: Nat` gives the result type. After `:=` comes the rule that uses `n`.\n\nTo call a function, put its argument after a space. In `bump 2`, replace `n` by `2` in the rule. You get `2 + 1`.',
         'Функция превращает входное значение в результат. В первой строке `(n : Nat)` даёт имя входному значению, а последнее `: Nat` указывает тип результата. После `:=` идёт правило, использующее `n`.\n\nПри вызове функции пишите аргумент через пробел. Для `bump 2` замените в правиле `n` на `2`. Получится `2 + 1`.'),
       'def bump (n : Nat) : Nat := n + 1\n#eval bump 7',
       read(t('What is the result of this call?', 'Каков результат этого вызова?'),
            t('Locate the input name in the body.', 'Найдите имя входного значения в теле.'),
            t('Use seven in place of `n`.', 'Вместо `n` поставьте семь.'),
            option('8', t('The rule becomes `7 + 1`, which gives eight.', 'Правило превращается в `7 + 1`, то есть восемь.')),
            option('7', t('Seven is the argument. Apply the rule to it.', 'Семь — аргумент. Примените к нему правило.')),
            option('1', t('One is added to the argument.', 'Единица прибавляется к аргументу.'))),
       choose(t('Call `bump` on the number four.', 'Вызовите `bump` для числа четыре.'),
              t('Put the function before its input.', 'Поставьте функцию перед её входным значением.'),
              t('Supply exactly one argument after the space.', 'После пробела передайте ровно один аргумент.'),
              option('bump 4', t('The function receives four.', 'Функция получает четыре.')),
              option('4 bump', t('This puts a number in the function position.', 'Здесь на месте функции стоит число.')),
              option('bump', t('This names the function without supplying an input.', 'Здесь указана функция без аргумента.'))),
       check='#guard bump 7 == 8')

term('arrow', 'A → B', t('Function type', 'Тип функции'),
     t('A function of this type accepts an input of type `A` and produces a result of type `B`. Read successive arrows from the right.',
       'Такая функция принимает аргумент типа `A` и возвращает результат типа `B`. Цепочка стрелок группируется справа.'),
     'Nat → Bool', t('A natural number goes in and a Boolean comes out.', 'На входе натуральное число, на выходе логическое значение.'))
lesson('function-type', t('Read an arrow', 'Читаем стрелку'), 'arrow type application',
       t('A function itself has a type. Read `Nat → Nat` as “takes a natural number and returns a natural number”. It describes both `bump` and a function that doubles its input. You need the body to tell their calculations apart. Lean may print the input binder and result type separately. Compare the function below with its result.',
         'У самой функции есть тип. Читайте `Nat → Nat` как «принимает натуральное число и возвращает натуральное число». Такой тип подходит и для `bump`, и для удвоения. Чтобы различить вычисления, нужно прочитать тело. Lean может вывести параметр и тип результата по отдельности. Сравните функцию ниже с её результатом.'),
       'def price (child : Bool) : Nat :=\n  if child then 2 else 5\n#check price\n#check price true',
       read(t('Which type describes `price` before any call?', 'Каков тип самой функции `price` до вызова?'),
            t('Identify the type inside the binder.', 'Найдите тип внутри скобок параметра.'),
            t('Read from the input type to the result type.', 'Читайте от типа аргумента к типу результата.'),
            option('Bool → Nat', t('The flag is a Boolean and both prices are natural numbers.', 'Флаг имеет логический тип, а обе цены — натуральные числа.')),
            option('Nat → Bool', t('This would take a number and produce a flag.', 'Здесь на входе число, а на выходе флаг.')),
            option('Nat', t('This is the type of the result `price true`.', 'Это тип результата `price true`.'))),
       fill(t('Insert the single arrow symbol between these types.', 'Вставьте между типами один знак стрелки.'),
            'def fee : Bool ___ Nat := price', '→',
            t('The left type describes the input.', 'Слева стоит тип аргумента.'),
            t('Use the arrow pointing towards the result.', 'Стрелка должна указывать на результат.'),
            t('The entire function is named `fee` as well.', 'Теперь у всей функции есть и имя `fee`.'), ['→', '←', '⇒']),
       check='example : Bool → Nat := price\nexample : Nat := price true\n#guard price true == 2')

term('partial', 'f x y', t('Partial application', 'Частичное применение'),
     t('Read `f x y` as `(f x) y`. Supplying only `x` can leave a function waiting for `y`.',
       'Читайте `f x y` как `(f x) y`. После передачи одного `x` может остаться функция, ожидающая `y`.'),
     'Nat → Nat → Nat', t('The first input gives a function of type `Nat → Nat`.', 'После первого аргумента получится функция типа `Nat → Nat`.'))
lesson('two-inputs', t('One argument at a time', 'По одному аргументу'), 'partial arrow binder',
       t('The compact binder `(a b : Nat)` gives two names the same type. In `leftOver 8 3`, the first argument replaces `a` and the second replaces `b`. This gives `8 - 3`.\n\nThe type `Nat → Nat → Nat` groups as `Nat → (Nat → Nat)`. After one argument we still have a function. Applying it to the second one gives the final number.',
         'В краткой записи `(a b : Nat)` два имени имеют один тип. В `leftOver 8 3` первый аргумент заменяет `a`, второй — `b`. Получаем `8 - 3`.\n\nТип `Nat → Nat → Nat` группируется как `Nat → (Nat → Nat)`. После одного аргумента у нас ещё есть функция. Применив её ко второму аргументу, получаем число.'),
       'def leftOver (a b : Nat) : Nat := a - b\n#check leftOver 9\n#eval leftOver 9 4',
       read(t('What does `leftOver 9` still need?', 'Чего ещё не хватает `leftOver 9`?'),
            t('Count the input names.', 'Сосчитайте имена аргументов.'),
            t('The nine has already filled the position of `a`.', 'Девятка уже заняла место `a`.'),
            option(t('One natural number', 'Одного натурального числа'), t('Only `b` is missing. The remaining type is `Nat → Nat`.', 'Осталось передать `b`. Оставшийся тип — `Nat → Nat`.')),
            option(t('Two natural numbers', 'Двух натуральных чисел'), t('That count applies before supplying nine.', 'Столько требовалось до передачи девятки.')),
            option(t('Nothing', 'Ничего'), t('The subtraction still needs its second input.', 'Для вычитания ещё нужен второй аргумент.'))),
       choose(t('Use `leftOver` to subtract two from six.', 'Вычтите два из шести с помощью `leftOver`.'),
              t('Look at the order of names in the subtraction.', 'Проверьте порядок имён при вычитании.'),
              t('Supply six for `a` and two for `b`.', 'Передайте шесть для `a` и два для `b`.'),
              option('leftOver 6 2', t('This evaluates to four.', 'Получится четыре.')),
              option('leftOver 2 6', t('Reversing the arguments gives zero in `Nat`.', 'При обратном порядке аргументов в `Nat` получится ноль.')),
              option('leftOver (6 - 2)', t('The grouped subtraction supplies just one argument.', 'Вычитание в скобках даёт только один аргумент.'))),
       check='example : Nat → Nat := leftOver 9\n#guard leftOver 9 4 == 5')

lesson('nested', t('Which call happens inside?', 'Какой вызов находится внутри?'), 'application partial',
       t('A call binds more tightly than `+`. Read `bump 4 + 2` as `(bump 4) + 2`. To feed the sum itself to a function, write `bump (4 + 2)`.\n\nIn `f (g x)`, the inner call supplies one argument to the outer function. Below `doubleIt` adds a number to itself and `bump` adds one.',
         'У вызова функции приоритет выше, чем у `+`. Читайте `bump 4 + 2` как `(bump 4) + 2`. Чтобы передать в функцию саму сумму, напишите `bump (4 + 2)`.\n\nВ `f (g x)` внутренний вызов даёт один аргумент внешней функции. Ниже `doubleIt` складывает число с самим собой, а `bump` добавляет единицу.'),
       'def doubleIt (n : Nat) : Nat := n + n\n#eval doubleIt (bump 3)',
       read(t('What does the outer function return?', 'Что возвращает внешняя функция?'),
            t('Work from the innermost parentheses.', 'Начните с самых внутренних скобок.'),
            t('The argument passed to `doubleIt` is four.', 'В `doubleIt` передаётся четыре.'),
            option('8', t('Doubling the result of `bump 3` gives eight.', 'Удвоение результата `bump 3` даёт восемь.')),
            option('7', t('Seven would come from doubling first and then adding one.', 'Семь получится, если сначала удвоить, а потом прибавить единицу.')),
            option('4', t('Four is only the inner result.', 'Четыре — только внутренний результат.'))),
       choose(t('Double five first, then add one with `bump`.', 'Сначала удвойте пять, затем добавьте единицу с помощью `bump`.'),
              t('The outer function receives the intermediate value.', 'Внешняя функция получает промежуточное значение.'),
              t('Keep the call to `doubleIt` inside parentheses.', 'Поместите вызов `doubleIt` в скобки.'),
              option('bump (doubleIt 5)', t('This supplies ten to `bump`.', 'Здесь в `bump` передаётся десять.')),
              option('doubleIt (bump 5)', t('This adds one before doubling.', 'Здесь единица добавляется до удвоения.')),
              option('bump doubleIt 5', t('The first argument to `bump` would be a function. It expects a number.', 'Первым аргументом `bump` оказалась бы функция. Ожидается число.'))),
       visual='calls', check='#guard doubleIt (bump 3) == 8\n#guard bump (doubleIt 5) == 11')

term('lambda', 'fun x =>', t('Anonymous function', 'Анонимная функция'),
     t('The input names follow `fun`. The expression after `=>` is the rule for the result. Lean also accepts `λ` for `fun`.',
       'После `fun` идут имена аргументов. Выражение после `=>` задаёт правило вычисления. Вместо `fun` в Lean можно писать `λ`.'),
     'fun (n : Nat) => n + 2', t('Given a natural number, add two to it.', 'К переданному натуральному числу прибавляем два.'))
lesson('anonymous', t('A function without a name', 'Функция без имени'), 'lambda arrow binder',
       t('You can write a function directly. Read `fun (x : Nat) => x + 1` as “given x, return x plus one”. You may also see `λ` for `fun`. The arrow `=>` introduces the body, while `→` separates types. Put parentheses around the function to call it immediately.',
         'Функцию можно записать прямо в выражении. Читайте `fun (x : Nat) => x + 1` как «получив x, верни x плюс один». Вместо `fun` встречается и `λ`. Стрелка `=>` открывает тело, а `→` разделяет типы. Чтобы сразу применить функцию, заключите её в скобки.'),
       '#eval (fun (k : Nat) => k + 3) 5',
       read(t('Which part supplies the value for `k`?', 'Какая часть задаёт значение `k`?'),
            t('Find where the anonymous function ends.', 'Найдите конец анонимной функции.'),
            t('Look just past the closing parenthesis of the whole function.', 'Посмотрите сразу за закрывающей скобкой всей функции.'),
            option('5', t('Five is the argument, so the body computes `5 + 3`.', 'Пять — аргумент, поэтому в теле вычисляется `5 + 3`.')),
            option('3', t('Three is a fixed number inside the rule.', 'Три — постоянное число внутри правила.')),
            option('Nat', t('This describes the input type.', 'Это тип аргумента.'))),
       fill(t('Insert the two ASCII characters that introduce the function body.', 'Вставьте два знака ASCII перед телом функции.'),
            'fun (x : Nat) ___ x + x', '=>',
            t('The parameter is already complete.', 'Параметр уже записан полностью.'),
            t('Look between the binder and the body in the example.', 'Посмотрите на знаки между параметром и телом в примере.'),
            t('The function returns its input doubled.', 'Функция возвращает удвоенный аргумент.')),
       check='#guard (fun (k : Nat) => k + 3) 5 == 8')

term('higher', '(f : A → B)', t('Function as input', 'Функция как аргумент'),
     t('The entire arrow type belongs to the parameter. Each use of that parameter can call the supplied function.',
       'Весь тип со стрелкой относится к параметру. Через этот параметр можно вызывать переданную функцию.'),
     'fun (f : Nat → Nat) => f 4', t('The input is a function. The result is its value at four.', 'На входе функция. Результат — её значение в точке четыре.'))
lesson('higher-order', t('Pass a rule as an input', 'Передаём правило как аргумент'), 'higher arrow application',
       t('Functions are also values. In `(f : Nat → Nat)`, the whole type of `f` is inside the parentheses. If we supply `doubleIt`, then `f (f 2)` means `doubleIt (doubleIt 2)`, giving eight. Now supply the function that adds one.',
         'Функции — тоже значения. В `(f : Nat → Nat)` весь тип `f` заключён в скобки. Если передать `doubleIt`, то `f (f 2)` означает `doubleIt (doubleIt 2)`, что даёт восемь. Теперь передадим функцию, которая прибавляет единицу.'),
       'def runTwice (f : Nat → Nat) (n : Nat) : Nat :=\n  f (f n)\n#eval runTwice bump 4',
       read(t('Which calculation does this call perform?', 'Какое вычисление выполняет этот вызов?'),
            t('Pair the two supplied arguments with their binders.', 'Сопоставьте два аргумента с параметрами.'),
            t('Replace every occurrence of `f` with `bump`.', 'Замените каждое вхождение `f` на `bump`.'),
            option('bump (bump 4)', t('The inner call produces five. The outer call then produces six.', 'Внутренний вызов даёт пять, внешний — шесть.')),
            option('bump 4', t('This accounts for just one use of `f`.', 'Здесь учтено только одно применение `f`.')),
            option('doubleIt 4', t('Applying a function twice need not double a number.', 'Двойное применение функции не обязано удваивать число.'))),
       choose(t('Apply the doubling rule twice to three.', 'Дважды примените к трём правило удвоения.'),
              t('Pass the rule itself before the number.', 'Перед числом передайте само правило.'),
              t('The first argument must have type `Nat → Nat`.', 'У первого аргумента должен быть тип `Nat → Nat`.'),
              option('runTwice doubleIt 3', t('Three becomes six and then twelve.', 'Три превращается в шесть, затем в двенадцать.')),
              option('runTwice (doubleIt 3) 3', t('The first argument would be six, a number.', 'Первым аргументом было бы число шесть.')),
              option('runTwice bump 3', t('This applies the increment rule twice.', 'Здесь дважды применяется прибавление единицы.'))),
       check='#guard runTwice bump 4 == 6\n#guard runTwice doubleIt 3 == 12')

term('let', 'let', t('Local definition', 'Локальное определение'),
     t('A local name is available in the rest of the enclosing expression. Indentation helps show where it ends.',
       'Локальное имя доступно в оставшейся части окружающего выражения. Отступы помогают найти конец этой области.'),
     'let a := 5\na + 1', t('In this expression the name `a` stands for five.', 'В этом выражении имя `a` обозначает пять.'))
lesson('local', t('A name for an intermediate value', 'Имя для промежуточного значения'), 'let binder application',
       t('A `let` gives an intermediate result a local name. Lean can infer its type from the value. Here the indented lines form one body. The final line of that body gives the result. For `bill 1`, the local value `base` is two, so the bill is three. Outside the definition this local name is gone.',
         '`let` даёт промежуточному результату локальное имя. Lean может вывести тип по значению. Здесь строки с отступом образуют одно тело. Последняя строка тела задаёт результат. Для `bill 1` локальное значение `base` равно двум, и счёт равен трём. За пределами определения это локальное имя недоступно.'),
       'def bill (tickets : Nat) : Nat :=\n  let base := doubleIt tickets\n  base + 1\n#eval bill 4',
       read(t('Which value is local to this call, before the final addition?', 'Каково локальное значение в этом вызове до последнего сложения?'),
            t('Find the expression assigned to `base`.', 'Найдите выражение, задающее `base`.'),
            t('Substitute four for `tickets` in that line alone.', 'Подставьте четыре вместо `tickets` только в этой строке.'),
            option('8', t('Doubling four gives the local value eight.', 'Удвоение четырёх даёт локальное значение восемь.')),
            option('9', t('This is the final result after adding one.', 'Это итог после прибавления единицы.')),
            option('4', t('This is the number of tickets before doubling.', 'Это число билетов до удвоения.'))),
       fill(t('Reuse the local name from the preceding line.', 'Используйте локальное имя из предыдущей строки.'),
            'def extra (n : Nat) : Nat :=\n  let cost := n + 2\n  ___ + 1', 'cost',
            t('Find the name introduced inside the body.', 'Найдите имя, введённое внутри тела.'),
            t('Copy the word between `let` and `:=`.', 'Скопируйте слово между `let` и `:=`.'),
            t('The last line adds one to the intermediate cost.', 'Последняя строка прибавляет единицу к промежуточной стоимости.')),
       independent=True, check='#guard bill 4 == 9')


chapter('claims', t('From calculations to claims', 'От вычислений к утверждениям'),
        t('Read a proposition, its proof and the assumptions of a theorem.',
          'Прочитаем утверждение, его доказательство и предпосылки теоремы.'), 'pieces')

term('prop', 'Prop', t('Proposition', 'Высказывание'),
     t('A proposition is a statement one can try to prove. Its type is `Prop`. A proof of that statement has the statement itself as its type.',
       'Высказывание — утверждение, которое можно попытаться доказать. Его тип — `Prop`. Типом доказательства служит само высказывание.'),
     '#check (1 = 2)', t('This is a well-formed proposition even though it is false.', 'Это корректное высказывание, хотя оно ложно.'))
term('equality', '=', t('Equality', 'Равенство'),
     t('The proposition `a = b` asserts that two terms of the same type are equal. It does not assign a value.',
       'Высказывание `a = b` утверждает равенство двух термов одного типа. Значение при этом не присваивается.'),
     'bump 3 = 4', t('The entire call on the left is being compared to four.', 'Весь вызов слева сравнивается с четвёркой.'))
lesson('proposition', t('A statement can be false', 'Утверждение может быть ложным'), 'prop equality check',
       t('A single `=` forms a claim. For instance, `2 + 1 = 3` states that two expressions are equal. Lean calls a claim a proposition. The type of a proposition is `Prop`.\n\nThe command `#check` can tell you whether the claim is well formed. To establish its truth you would also need a proof.',
         'Один знак `=` образует утверждение. Например, `2 + 1 = 3` утверждает равенство выражений. Такое утверждение называют высказыванием. В Lean у высказываний тип `Prop`.\n\nКоманда `#check` позволяет проверить, правильно ли записано утверждение. Для установления его истинности нужно ещё и доказательство.'),
       '#check (2 + 1 = 3)\n#check (2 + 1 = 4)',
       read(t('What does the second command establish?', 'Что устанавливает вторая команда?'),
            t('Recall what a type query asks for.', 'Вспомните, о чём спрашивает запрос типа.'),
            t('Even a false equality can be a meaningful sentence.', 'Даже ложное равенство может быть осмысленным предложением.'),
            option(t('The equality has type `Prop`.', 'Равенство имеет тип `Prop`.'), t('The claim is meaningful, but three and four differ.', 'Утверждение осмысленно, однако три и четыре различны.')),
            option(t('The equality is proved.', 'Равенство доказано.'), t('Computing the left side gives three, so this equality is false.', 'Вычисление слева даёт три, поэтому равенство ложно.')),
            option(t('The whole expression has type `Nat`.', 'Всё выражение имеет тип `Nat`.'), t('Each side is a number. The entire equality is a claim.', 'С каждой стороны стоит число. Всё равенство — утверждение.'))),
       choose(t('State that applying `bump` to eight gives nine.', 'Запишите утверждение: применение `bump` к восьми даёт девять.'),
              t('Make a claim relating two values.', 'Составьте утверждение о связи двух значений.'),
              t('Place the input immediately after the function name.', 'Поставьте аргумент сразу за именем функции.'),
              option('bump 8 = 9', t('The call uses eight and the equality specifies nine as the result.', 'Функция получает восемь, а равенство задаёт результат девять.')),
              option('bump 9 = 8', t('The input and result are swapped.', 'Аргумент и результат поменялись местами.')),
              option('bump 8 + 9', t('This computes a sum. There is no equality.', 'Здесь вычисляется сумма. Равенства нет.'))),
       check='example : Prop := 2 + 1 = 4\nexample : 2 + 1 ≠ 4 := by decide')

term('beq', '==', t('Boolean comparison', 'Сравнение с результатом типа Bool'),
     t('The operator `==` runs a Boolean comparison for the type in use. For natural numbers it tests equality. A custom comparison needs its own justification.',
       'Оператор `==` выполняет сравнение для данного типа и возвращает логическое значение. Для натуральных чисел он проверяет равенство. Корректность собственного сравнения требует обоснования.'),
     '#eval 3 == 4', t('The comparison returns `false`.', 'Сравнение возвращает `false`.'))
lesson('two-equalities', t('One equals sign or two?', 'Один знак равенства или два?'), 'beq equality bool prop',
       t('For natural numbers, `3 == 3` computes the Boolean value `true`. In contrast, `3 = 3` states an equality that can have a proof. Count the signs first. Lean can sometimes convert a Boolean to a proposition when one is expected. Here we ask for the original types.',
         'Для натуральных чисел `3 == 3` вычисляет логическое значение `true`. Запись `3 = 3` выражает равенство, у которого может быть доказательство. Сначала сосчитайте знаки. Иногда Lean преобразует логическое значение в высказывание, если оно ожидается. Здесь нас интересуют исходные типы.'),
       '#check (4 == 7)\n#check (4 = 7)\n#eval 4 == 7',
       read(t('What are the two types, in order?', 'Какие два типа идут по порядку?'),
            t('Distinguish a test from a statement.', 'Отличите проверку от утверждения.'),
            t('The first line uses a double equals sign.', 'В первой строке двойной знак равенства.'),
            option('Bool, Prop', t('The test returns a Boolean. The single equality forms a proposition.', 'Проверка возвращает логическое значение. Один знак равенства образует высказывание.')),
            option('Prop, Bool', t('This reverses the meanings of the two operators.', 'Здесь смыслы двух операторов поменялись местами.')),
            option('false, false', t('These are Boolean values. The question asks for types.', 'Это логические значения. Вопрос о типах.'))),
       fill(t('Insert the single symbol for a proposition asserting equality.', 'Вставьте один знак, образующий утверждение о равенстве.'),
            '#check (bump 4 ___ 5)', '=',
            t('We want an expression of type `Prop`.', 'Нужно выражение типа `Prop`.'),
            t('Use the operator from the second line.', 'Используйте оператор из второй строки.'),
            t('This expression claims that the result is five.', 'Выражение утверждает, что результат равен пяти.')),
       check='example : Bool := 4 == 7\nexample : Prop := 4 = 7\n#guard !(4 == 7)')

term('theorem', 'theorem', t('Named theorem', 'Именованная теорема'),
     t('After the parameters, the type states the claim. The body after `:=` must supply a proof. An `example` can check a proof without giving it a reusable name.',
       'После параметров тип формулирует утверждение. В теле после `:=` должно быть доказательство. С помощью `example` можно проверить доказательство, не давая ему имени.'),
     'theorem two : 1 + 1 = 2 := rfl', t('The name `two` can now be used as a proof of this equality.', 'Теперь имя `two` можно использовать как доказательство этого равенства.'))
term('rfl', 'rfl', t('Reflexivity', 'Рефлексивность'),
     t('This proof works when the two sides of an equality are the same up to the computation and unfolding allowed by Lean.',
       'Это доказательство подходит, когда обе стороны равенства совпадают с точностью до разрешённых в Lean вычислений и раскрытия определений.'),
     'example : 2 + 2 = 4 := rfl', t('The left side reduces to four.', 'После вычисления левая часть равна четырём.'))
lesson('proof', t('Where is the proof?', 'Где доказательство?'), 'theorem rfl equality',
       t('A theorem gives a proof a name. Read `theorem one : 0 + 1 = 1 := rfl` in three parts. The name is `one`. Its type is the proposition `0 + 1 = 1`. The body `rfl` proves it because the two sides agree by computation.\n\nAn equality can be true yet require more reasoning than this. In the example below, remember that `bump` adds one.',
         'Теорема даёт имя доказательству. Разберём `theorem one : 0 + 1 = 1 := rfl` по частям. Имя — `one`. Его тип — высказывание `0 + 1 = 1`. Тело `rfl` доказывает его, поскольку после вычисления стороны совпадают.\n\nДаже истинное равенство может требовать более сложных рассуждений. В примере ниже вспомните, что `bump` прибавляет единицу.'),
       'theorem nextFour : bump 4 = 5 := rfl\n#check nextFour',
       read(t('What is the type of `nextFour`?', 'Каков тип `nextFour`?'),
            t('Separate the theorem name from its body.', 'Отделите имя теоремы от её тела.'),
            t('Read the complete expression between `:` and `:=`.', 'Прочитайте всё выражение между `:` и `:=`.'),
            option('bump 4 = 5', t('The equality is the type of the named proof.', 'Равенство является типом именованного доказательства.')),
            option('Prop', t('That is the type of the equality itself, one level above the proof.', 'Это тип самого равенства, на один уровень выше доказательства.')),
            option('rfl', t('This is the proof supplied in the body.', 'Это доказательство, указанное в теле.'))),
       fill(t('Use the three-letter proof from the example for this computation.', 'Возьмите доказательство из трёх букв из примера для этого вычисления.'),
            'theorem nextFive : bump 5 = 6 := ___', 'rfl',
            t('Evaluate the two sides.', 'Вычислите обе стороны.'),
            t('Both sides reduce to six. Reuse the proof after `:=`.', 'Обе стороны дают шесть. Используйте доказательство после `:=`.'),
            t('Opening the definition gives `5 + 1 = 6`.', 'После раскрытия определения получаем `5 + 1 = 6`.')),
       check='example : bump 4 = 5 := nextFour')

term('hypothesis', '(h : P)', t('Hypothesis', 'Гипотеза'),
     t('A parameter whose type is a proposition supplies a proof of that proposition for use inside the declaration.',
       'Параметр, тип которого является высказыванием, даёт доказательство этого высказывания внутри объявления.'),
     '(n : Nat) (h : n = 3)', t('The first input is a number. The second is evidence that it equals three.', 'Первый аргумент — число. Второй — доказательство, что оно равно трём.'))
lesson('hypothesis', t('A fact as an input', 'Факт как аргумент'), 'hypothesis theorem binder',
       t('A parameter can supply evidence. In `(n : Nat) (h : n = 3)`, the name `n` stands for a number. The name `h` stands for a proof about that same number. A theorem may use an assumption directly if its type matches the conclusion.\n\nBelow, `<` means “less than”. A number equal to the bound would fail the test.',
         'Через параметр можно передать доказательство. В `(n : Nat) (h : n = 3)` имя `n` обозначает число, а `h` — доказательство о том же числе. Теорема может использовать предположение напрямую, если его тип совпадает с заключением.\n\nНиже `<` означает «меньше». Число, равное границе, условию не удовлетворяет.'),
       'theorem keepBound (n : Nat) (h : n < 6) :\n    n < 6 := h',
       read(t('What must a caller supply after the number?', 'Что требуется передать после числа?'),
            t('Read the second binder.', 'Прочитайте второй параметр.'),
            t('Ask what kind of object could have type `n < 6`.', 'Какой объект может иметь тип `n < 6`?'),
            option(t('A proof that this number is below six', 'Доказательство того, что это число меньше шести'), t('The theorem returns the very proof supplied as `h`.', 'Теорема возвращает то же доказательство, которое было передано как `h`.')),
            option(t('Another natural number', 'Ещё одно натуральное число'), t('The second binder contains a proposition.', 'Во втором параметре указано высказывание.')),
            option(t('Nothing, for every number is below six', 'Ничего, ведь любое число меньше шести'), t('Six itself refutes that reading.', 'Сама шестёрка опровергает такое прочтение.'))),
       choose(t('Name a proof that `n` is strictly below four.', 'Дайте имя доказательству того, что `n` строго меньше четырёх.'),
              t('The type of a proof states its claim.', 'Тип доказательства выражает его утверждение.'),
              t('Put the smaller number on the left of `<`.', 'Поставьте меньшее число слева от `<`.'),
              option('(h : n < 4)', t('This introduces the requested fact as `h`.', 'Нужный факт получает имя `h`.')),
              option('(h : Nat)', t('This supplies a number.', 'Так передаётся число.')),
              option('(h : 4 < n)', t('This says four is smaller than `n`.', 'Здесь четыре меньше `n`.'))),
       check='example : 3 < 6 := keepBound 3 (by decide)')

term('implies', 'P → Q', t('Implication', 'Импликация'),
     t('Between propositions the arrow says “if P, then Q”. A proof can take evidence of P and return evidence of Q.',
       'Между высказываниями стрелка читается «если P, то Q». Доказательство может принять доказательство P и вернуть доказательство Q.'),
     'a < b → b < c → a < c', t('The first two comparisons are assumptions. The last is the conclusion.', 'Первые два сравнения — предположения. Последнее — заключение.'))
lesson('implication', t('From a premise to a conclusion', 'От посылки к заключению'), 'implies hypothesis arrow',
       t('An arrow between propositions expresses an implication. Read `P → Q` as “if P, then Q”. Its proof is a function from proofs of `P` to proofs of `Q`. An implication alone gives you neither its premise nor the reverse implication.\n\nIn `P → Q → R` both premises are needed to obtain `R`. Read the example as a statement about three numbers. The command `#check` here inspects the claim.',
         'Стрелка между высказываниями выражает импликацию. Читайте `P → Q` как «если P, то Q». Её доказательство — функция из доказательств `P` в доказательства `Q`. Сама импликация не даёт ни посылки, ни обратной импликации.\n\nВ `P → Q → R` для получения `R` нужны обе посылки. Прочитайте пример как утверждение о трёх числах. Команда `#check` здесь проверяет тип утверждения.'),
       '#check (2 < 5 → 5 < 8 → 2 < 8)',
       read(t('Which part is the final conclusion?', 'Какая часть является итоговым заключением?'),
            t('Find the outer chain of arrows.', 'Найдите внешнюю цепочку стрелок.'),
            t('Look to the right of the last arrow.', 'Посмотрите направо от последней стрелки.'),
            option('2 < 8', t('With the first two comparisons given, the claim concludes that two is below eight.', 'Из первых двух сравнений следует, что два меньше восьми.')),
            option('2 < 5', t('This is the first premise.', 'Это первая посылка.')),
            option('5 < 8', t('This is the second premise.', 'Это вторая посылка.'))),
       choose(t('For a natural number `n`, say “if n is below four, then n is below nine”.', 'Для натурального `n` запишите «если n меньше четырёх, то n меньше девяти».'),
              t('Separate the condition from what follows.', 'Отделите условие от следствия.'),
              t('The part about four belongs before the arrow.', 'Часть о четвёрке идёт перед стрелкой.'),
              option('n < 4 → n < 9', t('The stricter bound is the premise.', 'Более строгое ограничение служит посылкой.')),
              option('n < 9 → n < 4', t('This converse fails when `n` is five.', 'Обратная импликация неверна при `n`, равном пяти.')),
              option('n < 4 → 9 < n', t('The second comparison puts nine below the number.', 'Во втором сравнении девять меньше данного числа.'))),
       check='example : 2 < 5 → 5 < 8 → 2 < 8 := fun h k => Nat.lt_trans h k')

term('forall', '∀', t('Universal quantifier', 'Квантор всеобщности'),
     t('Read `∀ x : A, P x` as “for every x of type A, P holds of x”. A proof must accept an arbitrary x.',
       'Читайте `∀ x : A, P x` как «для любого x типа A выполнено P от x». Доказательство должно принимать произвольный x.'),
     '∀ n : Nat, n = n', t('Every natural number equals itself.', 'Каждое натуральное число равно самому себе.'))
lesson('universal', t('One statement for every input', 'Одно утверждение для всех аргументов'), 'forall implies theorem',
       t('The symbol `∀` means “for every”. A comma ends the list of bound names. Both `∀ n : Nat, n = n` and `(n : Nat) → n = n` express the same claim. The right side can mention the input.\n\nA theorem can move the binder before its final colon. Here the proof works with an arbitrary `n` because opening `bump` gives the right side immediately.',
         'Символ `∀` означает «для любого». Запятая завершает список связанных имён. Записи `∀ n : Nat, n = n` и `(n : Nat) → n = n` выражают одно утверждение. Справа можно использовать входное значение.\n\nВ теореме параметр можно вынести перед последним двоеточием. Здесь доказательство работает при любом `n`, поскольку раскрытие `bump` сразу даёт правую часть.'),
       'theorem bumpRule (n : Nat) : bump n = n + 1 := rfl\n#check (∀ n : Nat, bump n = n + 1)\n#check bumpRule 12',
       read(t('Which claim does the proof `bumpRule 12` establish?', 'Какое утверждение доказывает `bumpRule 12`?'),
            t('Apply the theorem as you would a function.', 'Примените теорему как функцию.'),
            t('Use twelve in every position occupied by `n`.', 'Подставьте двенадцать во все места, занятые `n`.'),
            option('bump 12 = 12 + 1', t('The general rule now gives the equality for twelve.', 'Общее правило даёт равенство для двенадцати.')),
            option('bump 12 = 12', t('The rule adds one to the input.', 'Правило прибавляет к аргументу единицу.')),
            option('∀ n : Nat, n = 12', t('Choosing an input does not force every number to equal it.', 'Выбор аргумента не делает все числа равными ему.'))),
       fill(t('Use the single symbol meaning “for every”.', 'Вставьте один символ со смыслом «для любого».'),
            '___ k : Nat, k = k', '∀',
            t('The claim should cover every possible input.', 'Утверждение должно охватывать все возможные аргументы.'),
            t('Look just before the binder in the second line.', 'Посмотрите перед параметром во второй строке.'),
            t('The equality holds for every natural number.', 'Равенство верно для любого натурального числа.'), ['∀', '∃', '→']),
       check='example : ∀ n : Nat, bump n = n + 1 := bumpRule\nexample : bump 12 = 12 + 1 := bumpRule 12')


chapter('logic', t('Combine and qualify claims', 'Объединяем и уточняем утверждения'),
        t('Check bounds, find witnesses and track which choices depend on earlier ones.',
          'Проверим границы, найдём свидетелей и проследим зависимость одних величин от других.'), 'join')

term('predicate', 'A → Prop', t('Predicate', 'Предикат'),
     t('A predicate takes an input and forms a proposition about it. You still need a proof to establish that proposition.',
       'Предикат принимает аргумент и образует высказывание о нём. Чтобы установить его истинность, ещё нужно доказательство.'),
     'def Small (n : Nat) : Prop := n < 4', t('The claim `Small 2` unfolds to `2 < 4`.', 'Высказывание `Small 2` раскрывается в `2 < 4`.'))
term('bound', '≤', t('Inclusive bound', 'Нестрогое неравенство'),
     t('In `a ≤ b` the left side may be smaller or equal. The strict comparison `a < b` excludes equality.',
       'В `a ≤ b` левая часть может быть меньше правой или равна ей. Строгое сравнение `a < b` исключает равенство.'),
     '4 ≤ 4', t('This holds because equality is allowed.', 'Это верно, поскольку равенство допускается.'))
lesson('predicate', t('Give a property a name', 'Даём имя свойству'), 'predicate bound prop',
       t('A predicate is a function whose result is a proposition. For example, `def Small (n : Nat) : Prop := n < 4` lets us write `Small 2` for `2 < 4`. Defining a predicate leaves open which inputs satisfy it.\n\nThe symbol `≤` means “less than or equal to”. It includes the endpoint.',
         'Предикат — функция, результат которой является высказыванием. Например, после `def Small (n : Nat) : Prop := n < 4` можно писать `Small 2` вместо `2 < 4`. Какие аргументы удовлетворяют предикату, ещё предстоит выяснить.\n\nЗнак `≤` означает «меньше или равно». Граница включается.'),
       'def Fits (n : Nat) : Prop := n ≤ 8\n#check Fits 8',
       read(t('What does `Fits 8` mean after unfolding?', 'Что означает `Fits 8` после раскрытия определения?'),
            t('Substitute the argument into the predicate body.', 'Подставьте аргумент в тело предиката.'),
            t('Keep the comparison symbol unchanged.', 'Сохраните знак сравнения.'),
            option('8 ≤ 8', t('Both sides are eight, which the inclusive comparison allows.', 'С обеих сторон восемь. Нестрогое сравнение допускает равенство.')),
            option('8 < 8', t('This strict comparison would exclude the endpoint.', 'Строгое сравнение исключило бы границу.')),
            option('8 == 8', t('That is a Boolean equality test.', 'Это проверка равенства с результатом типа Bool.'))),
       choose(t('Define a property saying that a natural number is strictly below five.', 'Определите свойство натурального числа быть строго меньше пяти.'),
              t('A property has a proposition as its result.', 'Результат предиката — высказывание.'),
              t('Use a comparison excluding the endpoint.', 'Используйте сравнение, исключающее границу.'),
              option('def Low (n : Nat) : Prop := n < 5', t('The body excludes five and includes four.', 'Тело исключает пять и допускает четыре.')),
              option('def Low (n : Nat) : Prop := n ≤ 5', t('This would include five.', 'Здесь допускается пять.')),
              option('def Low (n : Nat) : Prop := 5 < n', t('This places the number above five.', 'Здесь число больше пяти.'))),
       check='example : Fits 8 := by unfold Fits; decide')

term('and', '∧', t('Conjunction', 'Конъюнкция'),
     t('To establish `P ∧ Q`, prove both parts. A proof of the conjunction lets you recover each part.',
       'Чтобы доказать `P ∧ Q`, докажите обе части. Из доказательства конъюнкции можно получить каждую часть.'),
     '3 ≤ n ∧ n ≤ 8', t('This describes an interval including both endpoints.', 'Так задаётся промежуток с обеими границами.'))
lesson('both', t('Two bounds on one number', 'Две границы для одного числа'), 'and bound predicate',
       t('Read `∧` as “and”. Both claims must hold for the same input. For `3 ≤ n ∧ n ≤ 8`, the value five works, while two fails the lower bound. Check each endpoint separately.',
         'Читайте `∧` как «и». Оба утверждения должны выполняться для одного и того же аргумента. В `3 ≤ n ∧ n ≤ 8` пятёрка подходит, а двойка нарушает нижнюю границу. Проверьте каждую границу отдельно.'),
       'def InRange (n : Nat) : Prop :=\n  3 ≤ n ∧ n ≤ 8',
       read(t('Which value satisfies `InRange`?', 'Какое значение удовлетворяет `InRange`?'),
            t('Eliminate a value as soon as either comparison fails.', 'Исключите значение, если хотя бы одно сравнение неверно.'),
            t('Equality is permitted on both sides.', 'Равенство допускается с обеих сторон.'),
            option('8', t('Both `3 ≤ 8` and `8 ≤ 8` hold.', 'Верны и `3 ≤ 8`, и `8 ≤ 8`.')),
            option('1', t('One is below the lower bound.', 'Один меньше нижней границы.')),
            option('10', t('Ten exceeds the upper bound.', 'Десять превышает верхнюю границу.'))),
       fill(t('Insert one symbol requiring both comparisons.', 'Вставьте один знак, требующий выполнения обоих сравнений.'),
            '1 ≤ n ___ n < 6', '∧',
            t('Every acceptable number must pass two checks.', 'Каждое подходящее число должно пройти две проверки.'),
            t('Use the connective that joins the bounds of `InRange`.', 'Используйте связку между границами в `InRange`.'),
            t('This interval includes one and excludes six.', 'Этот промежуток включает один и исключает шесть.'), ['∧', '∨', '→']),
       visual='interval', check='example : InRange 8 := by unfold InRange; decide\nexample : ¬ InRange 1 ∧ ¬ InRange 10 := by unfold InRange; decide')

term('or', '∨', t('Disjunction', 'Дизъюнкция'),
     t('Read `P ∨ Q` as inclusive “or”. Evidence for either side suffices. Both can hold.',
       'Читайте `P ∨ Q` как неисключающее «или». Достаточно доказательства любой стороны. Могут выполняться обе.'),
     'n = 2 ∨ n = 5', t('The number may equal two or five.', 'Число может быть равно двум или пяти.'))
lesson('either', t('One side is enough', 'Достаточно одной стороны'), 'or and',
       t('Read `∨` as “or”. To prove a disjunction, you may prove either side. If both hold, the disjunction still holds. For example, four satisfies both parts of `4 = 4 ∨ 4 < 7`.',
         'Читайте `∨` как «или». Для доказательства дизъюнкции можно доказать любую сторону. Если верны обе, дизъюнкция тоже верна. Например, в `4 = 4 ∨ 4 < 7` верны обе части.'),
       'def Admitted (n : Nat) : Prop :=\n  n = 3 ∨ n < 5',
       read(t('For `Admitted 3`, which parts hold?', 'Какие части истинны для `Admitted 3`?'),
            t('Check each side independently.', 'Проверьте каждую сторону отдельно.'),
            t('Compare three with three, then with five.', 'Сравните три с тремя, затем с пятью.'),
            option(t('Both parts', 'Обе части'), t('Three equals three and is below five. Inclusive “or” permits this.', 'Три равно трём и меньше пяти. Неисключающее «или» это допускает.')),
            option(t('Only the left part', 'Только левая часть'), t('The strict inequality also holds.', 'Строгое неравенство тоже верно.')),
            option(t('Neither part', 'Ни одна часть'), t('Even the equality alone would suffice.', 'Хватило бы даже одного равенства.'))),
       choose(t('State that `n` is either zero or seven.', 'Запишите, что `n` равно нулю или семи.'),
              t('Each alternative should be a complete claim.', 'Каждый вариант должен быть полным утверждением.'),
              t('Join two equalities with the symbol for “or”.', 'Соедините два равенства знаком «или».'),
              option('n = 0 ∨ n = 7', t('Either equality suffices.', 'Подходит любое из двух равенств.')),
              option('n = 0 ∧ n = 7', t('No natural number can equal both zero and seven.', 'Натуральное число не может одновременно равняться нулю и семи.')),
              option('n ≤ 7', t('This also allows every number between zero and seven.', 'Здесь подходят и все числа между нулём и семью.'))),
       check='example : Admitted 3 := by unfold Admitted; decide\nexample : 3 = 3 ∧ 3 < 5 := by decide')

term('not', '¬', t('Negation', 'Отрицание'),
     t('A proof of `¬ P` turns any proof of `P` into a contradiction. The notation `a ≠ b` abbreviates `¬ (a = b)`.',
       'Доказать `¬ P` означает вывести противоречие из любого доказательства `P`. Запись `a ≠ b` сокращает `¬ (a = b)`.'),
     '¬ (n = 2 ∨ n = 5)', t('The number is neither two nor five.', 'Число не равно ни двум, ни пяти.'))
lesson('negation', t('What does the negation cover?', 'На что распространяется отрицание?'), 'not or implies',
       t('Read `¬ P` as “P is impossible”. In Lean this means `P → False`, where `False` is the proposition of contradiction. For example, `2 ≠ 5` is short for `¬ (2 = 5)`.\n\nParentheses decide how far a negation extends. Here it covers an entire disjunction.',
         'Читайте `¬ P` как «P невозможно». В Lean это означает `P → False`, где `False` — высказывание, выражающее противоречие. Например, `2 ≠ 5` сокращает `¬ (2 = 5)`.\n\nСкобки определяют область действия отрицания. Здесь оно охватывает всю дизъюнкцию.'),
       'def Allowed (n : Nat) : Prop :=\n  ¬ (n = 0 ∨ n = 7)',
       read(t('Which number is allowed?', 'Какое число допустимо?'),
            t('Find the values ruled out by the expression in parentheses.', 'Найдите значения, исключённые условием в скобках с отрицанием.'),
            t('Either equality would violate the outer negation.', 'Любое из равенств нарушит внешнее отрицание.'),
            option('2', t('Two differs from both zero and seven.', 'Два отличается и от нуля, и от семи.')),
            option('0', t('At zero the left equality holds.', 'При нуле верно левое равенство.')),
            option('7', t('At seven the right equality holds.', 'При семи верно правое равенство.'))),
       fill(t('Insert the single symbol saying these values differ.', 'Вставьте один знак, сообщающий, что значения различны.'),
            'n ___ 7', '≠',
            t('We need a negated equality.', 'Нужно отрицание равенства.'),
            t('Choose the crossed-out equals sign.', 'Выберите перечёркнутый знак равенства.'),
            t('This is short for `¬ (n = 7)`.', 'Это сокращение для `¬ (n = 7)`.'), ['=', '≠', '≤']),
       check='example : Allowed 2 := by unfold Allowed; decide')

term('iff', '↔', t('Equivalence', 'Равносильность'),
     t('A proof of `P ↔ Q` supplies two implications, one in each direction.',
       'Доказательство `P ↔ Q` даёт две импликации, по одной в каждую сторону.'),
     'n ≤ 0 ↔ n = 0', t('For natural numbers, either side implies the other.', 'Для натуральных чисел каждая сторона влечёт другую.'))
lesson('equivalence', t('A promise in both directions', 'Утверждение в обе стороны'), 'iff implies predicate',
       t('Read `P ↔ Q` as “P if and only if Q”. You can go from a proof of `P` to a proof of `Q` and also back. A single arrow would state only one direction. Here `Fits n` means `n ≤ 8`, and there are no natural numbers between eight and nine.',
         'Читайте `P ↔ Q` как «P тогда и только тогда, когда Q». От доказательства `P` можно перейти к доказательству `Q` и обратно. Обычная стрелка выражала бы только одно направление. Здесь `Fits n` означает `n ≤ 8`, а между восемью и девятью нет натуральных чисел.'),
       '#check (∀ n : Nat, Fits n ↔ n < 9)',
       read(t('If the displayed claim is proved, what follows from `n < 9`?', 'Если показанное утверждение доказано, что следует из `n < 9`?'),
            t('Start on the right of the double arrow.', 'Начните справа от двусторонней стрелки.'),
            t('Use the implication from right to left.', 'Используйте импликацию справа налево.'),
            option('Fits n', t('The reverse direction gives exactly the named property.', 'Обратное направление даёт именно указанное свойство.')),
            option('n = 8', t('Seven also satisfies the bound.', 'Семь тоже удовлетворяет ограничению.')),
            option('n < 8', t('Eight is below nine but is not below eight.', 'Восемь меньше девяти, но не меньше восьми.'))),
       check='example : ∀ n : Nat, Fits n ↔ n < 9 := by\n  intro n\n  unfold Fits\n  omega')

term('exists', '∃', t('Existence', 'Существование'),
     t('Read `∃ x : A, P x` as “there is at least one x of type A satisfying P”. An explicit proof may present a witness and a proof about it.',
       'Читайте `∃ x : A, P x` как «существует хотя бы один x типа A, для которого верно P». В явном доказательстве можно указать свидетеля и доказать нужный факт о нём.'),
     '∃ n : Nat, n + 1 = 4', t('Three is a witness because three plus one equals four.', 'Три — свидетель, поскольку три плюс один равно четырём.'))
lesson('witness', t('Find a witness', 'Находим свидетеля'), 'exists forall equality',
       t('The symbol `∃` means “there exists”. To justify `∃ n : Nat, n + 1 = 4`, give a witness, three, and show that `3 + 1 = 4`. The notation `⟨3, rfl⟩` packages that witness and proof.\n\nAn existence claim by itself says nothing about uniqueness. The keyword `example` checks an unnamed proof.',
         'Знак `∃` означает «существует». Для `∃ n : Nat, n + 1 = 4` укажите свидетеля — три — и покажите, что `3 + 1 = 4`. Запись `⟨3, rfl⟩` объединяет свидетеля и доказательство.\n\nСамо утверждение о существовании ничего не говорит о единственности. Слово `example` позволяет проверить безымянное доказательство.'),
       'example : ∃ n : Nat, doubleIt n = 8 :=\n  ⟨4, rfl⟩',
       read(t('Which part supplies the witness?', 'Какая часть задаёт свидетеля?'),
            t('Find the pair after the definition sign.', 'Найдите пару после знака определения.'),
            t('The first component gives the chosen input.', 'Первая часть задаёт выбранный аргумент.'),
            option('4', t('Four is the input whose double is eight.', 'Четыре — аргумент, при удвоении которого получаем восемь.')),
            option('8', t('Eight is the required output.', 'Восемь — требуемый результат.')),
            option('rfl', t('This proves the equality for the chosen witness.', 'Это доказательство равенства для выбранного свидетеля.'))),
       fill(t('Enter the witness as a single decimal digit.', 'Впишите свидетеля одной десятичной цифрой.'),
            'example : ∃ n : Nat, bump n = 7 :=\n  ⟨___, rfl⟩', '6',
            t('Work backwards from the target value.', 'Начните с требуемого результата и идите назад.'),
            t('Adding one to your digit must give seven.', 'Прибавив к цифре единицу, вы должны получить семь.'),
            t('Six is a witness because `bump 6` reduces to seven.', 'Шесть — свидетель, так как `bump 6` после вычисления равно семи.')),
       visual='package', check='example : ∃ n : Nat, bump n = 7 := ⟨6, rfl⟩')

lesson('quantifier-order', t('Who chooses first?', 'Кто выбирает первым?'), 'forall exists binder',
       t('Read quantifiers in order. In `∀ x : Nat, ∃ y : Nat, y = x`, first receive a number and then choose a witness. The witness may depend on the number. Reversing those quantifiers would demand one fixed witness for every input. Try zero and one.\n\nCompare these two new claims before answering.',
         'Читайте кванторы по порядку. В `∀ x : Nat, ∃ y : Nat, y = x` сначала получаем число, затем выбираем свидетеля. Он может зависеть от числа. При обратном порядке понадобился бы один и тот же свидетель для всех аргументов. Попробуйте ноль и единицу.\n\nСравните два новых утверждения перед ответом.'),
       '#check (∀ n : Nat, ∃ m : Nat, m = n + 1)\n#check (∃ m : Nat, ∀ n : Nat, m = n + 1)',
       read(t('Which claim can use a different successor for each input?', 'В каком утверждении можно выбирать своё следующее число для каждого аргумента?'),
            t('Find where the witness is chosen.', 'Найдите место выбора свидетеля.'),
            t('To know the input first, the universal quantifier must come first.', 'Чтобы сначала узнать аргумент, поставьте квантор всеобщности первым.'),
            option(t('The first claim', 'В первом'), t('After receiving `n`, choose `m` equal to `n + 1`.', 'Получив `n`, выберите `m`, равное `n + 1`.')),
            option(t('The second claim', 'Во втором'), t('It would require the same number to equal both one and two.', 'Тут одно число должно равняться и единице, и двум.')),
            option(t('Both claims', 'В обоих'), t('Moving the witness outside the universal quantifier removes its dependence on the input.', 'При выносе свидетеля за квантор всеобщности исчезает его зависимость от аргумента.'))),
       choose(t('State that one fixed natural number is at most every natural number.', 'Запишите утверждение: некоторое фиксированное натуральное число не больше любого натурального числа.'),
              t('Decide which choice must remain fixed.', 'Определите, какой выбор должен остаться неизменным.'),
              t('Choose the witness first and place it to the left of `≤`.', 'Сначала выберите свидетеля и поставьте его слева от `≤`.'),
              option('∃ m : Nat, ∀ n : Nat, m ≤ n', t('Choose zero once. It works for every input.', 'Выберем ноль один раз. Он подходит для всех аргументов.')),
              option('∀ n : Nat, ∃ m : Nat, m ≤ n', t('This allows a fresh choice for each input.', 'Здесь для каждого аргумента можно делать новый выбор.')),
              option('∃ m : Nat, ∀ n : Nat, n ≤ m', t('This asks for a greatest natural number.', 'Здесь требуется наибольшее натуральное число.'))),
       independent=True,
       check='example : ∀ n : Nat, ∃ m : Nat, m = n + 1 := fun n => ⟨n + 1, rfl⟩\nexample : ¬ (∃ m : Nat, ∀ n : Nat, m = n + 1) := by\n  rintro ⟨m, h⟩\n  have := h m\n  omega\nexample : ∃ m : Nat, ∀ n : Nat, m ≤ n := ⟨0, Nat.zero_le⟩')




chapter('data', t('Lists and missing answers', 'Списки и отсутствие ответа'),
        t('Trace a definition through empty and nonempty inputs. Follow one recursive call at a time.',
          'Разберём определение на пустых и непустых входах. Проследим за рекурсивными вызовами.'), 'list')

term('list', 'List A', t('List', 'Список'),
     t('An ordered sequence of elements of one type. The list can be empty and may contain repetitions. The first position has index zero.',
       'Упорядоченная последовательность элементов одного типа. Список может быть пустым и может содержать повторы. Нумерация позиций начинается с нуля.'),
     '[4, 7, 4]', t('Three entries, with four occurring twice.', 'Три элемента, четвёрка встречается дважды.'))
lesson('list-type', t('A type with an argument', 'Тип с аргументом'), 'list type application',
       t('A list stores values in order. The type `List Nat` describes lists whose entries are natural numbers. Read it like a function call at the level of types. Changing the argument gives a different type, such as `List Bool`.\n\nIn `[8, 5]`, eight is at position zero and five at position one. The empty list `[]` may need a type annotation because it has no entries to inspect.',
         'Список хранит значения по порядку. Тип `List Nat` описывает списки натуральных чисел. Читайте его как вызов функции на уровне типов. Другой аргумент даёт другой тип, например `List Bool`.\n\nВ `[8, 5]` восьмёрка стоит на позиции ноль, пятёрка — на позиции один. Для пустого списка `[]` иногда нужно указать тип, ведь в нём нет элементов, по которым его можно вывести.'),
       'def stops : List Nat := [4, 7, 9]\n#check ([] : List Nat)',
       read(t('Which entry of `stops` is at position one?', 'Какой элемент `stops` занимает позицию один?'),
            t('Start the count at zero.', 'Начните счёт с нуля.'),
            t('Move one step to the right of the first entry.', 'Сдвиньтесь на один шаг вправо от первого элемента.'),
            option('7', t('Seven is the second entry, at position one.', 'Семёрка — второй элемент, она на позиции один.')),
            option('4', t('Four is at position zero.', 'Четвёрка находится на позиции ноль.')),
            option('9', t('Nine is at position two.', 'Девятка находится на позиции два.'))),
       fill(t('Use the element type of this list of flags.', 'Укажите тип элементов этого списка флагов.'),
            'def flags : List ___ := [true, false]', 'Bool',
            t('Identify what each entry has in common.', 'Определите, что общего у всех элементов.'),
            t('Use the type with values `true` and `false`.', 'Нужен тип со значениями `true` и `false`.'),
            t('Every entry in this list is a Boolean.', 'Каждый элемент списка — логическое значение.')),
       visual='lists', check='example : stops = [4, 7, 9] := rfl')

term('cons', '::', t('Prepend', 'Добавление в начало'),
     t('In `x :: xs`, the head `x` is one element and the tail `xs` is a list. A nonempty list has a unique head and tail.',
       'В `x :: xs` голова `x` — один элемент, а хвост `xs` — список. У непустого списка голова и хвост определены однозначно.'),
     '2 :: [3, 4]', t('The result is `[2, 3, 4]`.', 'Результат равен `[2, 3, 4]`.'))
lesson('list-parts', t('One element and the rest', 'Один элемент и остаток'), 'cons list',
       t('Build a longer list using `::`. For example, `2 :: [5]` places two at the front and gives `[2, 5]`. Read the operation backwards to split a nonempty list into its first element, the head, and a list of remaining elements, the tail. The tail of a one-element list is empty.',
         'Оператор `::` позволяет удлинить список. Например, `2 :: [5]` ставит двойку в начало и даёт `[2, 5]`. Читая запись в обратную сторону, можно разбить непустой список на первый элемент — голову — и список остальных элементов — хвост. У одноэлементного списка хвост пуст.'),
       '#eval 4 :: [7, 9]',
       read(t('Which expression is the tail of the result?', 'Какое выражение задаёт хвост результата?'),
            t('Remove the first entry once.', 'Один раз уберите первый элемент.'),
            t('Keep the remaining entries together as a list.', 'Оставьте остальные элементы вместе в виде списка.'),
            option('[7, 9]', t('After the head four, the entire list of remaining entries is `[7, 9]`.', 'После головы, равной четырём, остаётся список `[7, 9]`.')),
            option('4', t('This is the head.', 'Это голова.')),
            option('9', t('The tail includes seven as well and has list type.', 'Хвост включает и семёрку и имеет тип списка.'))),
       choose(t('Build `[1, 3, 5]` by adding one element to the front.', 'Постройте `[1, 3, 5]`, добавив один элемент в начало.'),
              t('Separate the first entry from the remaining list.', 'Отделите первый элемент от оставшегося списка.'),
              t('One element goes to the left of `::`.', 'Слева от `::` ставится один элемент.'),
              option('1 :: [3, 5]', t('The order of all three entries is preserved.', 'Порядок всех трёх элементов сохранён.')),
              option('5 :: [1, 3]', t('This puts five first.', 'Здесь первым будет пять.')),
              option('[1] :: [3, 5]', t('The first argument would be a list where a number is expected.', 'Первым аргументом был бы список там, где ожидается число.'))),
       check='example : 4 :: [7, 9] = [4, 7, 9] := rfl')

term('option', 'Option A', t('Optional value', 'Необязательное значение'),
     t('The two forms are `none` for absence and `some x` for a present value of type `A`. The meaning of absence depends on the definition.',
       'Есть две формы. `none` обозначает отсутствие значения, а `some x` — наличие значения типа `A`. Смысл отсутствия зависит от определения.'),
     'some false', t('A Boolean is present, and its value is false.', 'Логическое значение присутствует и равно false.'))
lesson('absence', t('Zero or no answer?', 'Ноль или отсутствие ответа?'), 'option type',
       t('Suppose zero is a valid ticket number. Using zero to signal “missing” would be ambiguous. The type `Option Nat` distinguishes `some 0`, an actual zero, from `none`, no number. For instance, `some 7` carries seven. The type annotation on `none` tells us what could have been present.',
         'Допустим, ноль — допустимый номер билета. Если нулём обозначить ещё и отсутствие билета, возникнет неоднозначность. Тип `Option Nat` различает `some 0`, настоящий ноль, и `none`, отсутствие числа. Например, `some 7` содержит семь. Указание типа у `none` сообщает, что могло бы здесь находиться.'),
       'def ticket : Option Nat := some 0\ndef missing : Option Nat := none',
       read(t('What do these two definitions record?', 'Что записано в этих двух определениях?'),
            t('Inspect the outer form of each body.', 'Посмотрите на внешнюю форму каждого тела.'),
            t('Only one form carries a number.', 'Только одна форма содержит число.'),
            option(t('A present zero, then no number', 'Сначала ноль, затем отсутствие числа'), t('The first body wraps zero in `some`. The second uses `none`.', 'Первое тело помещает ноль в `some`. Во втором стоит `none`.')),
            option(t('Two absent numbers', 'Два отсутствующих числа'), t('A zero inside `some` is a real answer.', 'Ноль внутри `some` — настоящий ответ.')),
            option(t('Two zeros', 'Два нуля'), t('The second definition contains no number at all.', 'Второе определение вообще не содержит числа.'))),
       fill(t('Use the one-word constructor for absence.', 'Вставьте одно слово, обозначающее отсутствие значения.'),
            'def vacant : Option Bool := ___', 'none',
            t('No flag should be stored here.', 'Флага здесь быть не должно.'),
            t('Use the same absence marker as for the missing ticket.', 'Используйте то же обозначение отсутствия, что и для отсутствующего билета.'),
            t('The absent case works for any element type.', 'Случай отсутствия возможен при любом типе элемента.')),
       check='example : ticket ≠ missing := by decide')

term('match', 'match', t('Pattern matching', 'Сопоставление с образцом'),
     t('Inspect the form of the value after `match`. Each `|` starts a branch. Names in its pattern are available on the right of `=>`.',
       'Определите форму значения после `match`. Каждый знак `|` открывает ветвь. Имена из образца доступны справа от `=>`.'),
     'match item with\n| none => 0\n| some x => x', t('A present number is returned unchanged. Absence gives zero.', 'Имеющееся число возвращается без изменения. При отсутствии получается ноль.'))
lesson('matching', t('Choose by the shape of the data', 'Выбираем по форме данных'), 'match option binder',
       t('A `match` inspects a value. Read each line starting with `|` as one case. A pattern such as `some n` gives a local name to the number inside. The expression after `=>` supplies that case’s result.\n\nFor `charge (some 2)`, the matching branch binds `n` to two and returns three. For `charge none`, the first branch supplies a fixed fee.',
         '`match` разбирает значение. Каждая строка, начинающаяся с `|`, задаёт один случай. Образец вроде `some n` даёт локальное имя числу внутри. Выражение после `=>` задаёт результат для этого случая.\n\nДля `charge (some 2)` подходящая ветвь связывает `n` с двойкой и возвращает три. Для `charge none` первая ветвь задаёт фиксированную плату.'),
       'def charge (item : Option Nat) : Nat :=\n  match item with\n  | none => 5\n  | some n => n + 1\n#eval charge (some 0)',
       read(t('What fee does this call return?', 'Какую плату вернёт этот вызов?'),
            t('Match the outside constructor before looking at the number.', 'Сначала определите внешний конструктор, затем посмотрите на число.'),
            t('The second branch receives zero as `n`.', 'Вторая ветвь получает ноль в качестве `n`.'),
            option('1', t('The number is present. Adding one to zero gives one.', 'Число есть. Прибавляя один к нулю, получаем один.')),
            option('5', t('Five is reserved for the absent case.', 'Пять предназначено для случая отсутствия.')),
            option('0', t('The selected branch changes the supplied number.', 'Выбранная ветвь изменяет переданное число.'))),
       fill(t('Return the number introduced by this pattern. Use its exact name.', 'Верните число, введённое этим образцом. Используйте его точное имя.'),
            '| some cost => ___', 'cost',
            t('Look on the pattern side of the arrow.', 'Посмотрите на образец слева от стрелки.'),
            t('Copy the name immediately after `some`.', 'Скопируйте имя сразу после `some`.'),
            t('This branch returns the stored value unchanged.', 'Ветвь возвращает значение без изменения.')),
       check='#guard charge (some 0) == 1\n#guard charge none == 5')

term('wildcard', '_', t('Ignored pattern', 'Образец без имени'),
     t('Inside a pattern, `_` matches without giving that part a usable name. In other positions an underscore can ask Lean to infer a missing term.',
       'В образце `_` подходит к значению, не давая ему доступного имени. В других позициях подчёркивание может просить Lean вывести пропущенный терм.'),
     '| head :: _ => some head', t('Only the first element is used.', 'Используется только первый элемент.'))
lesson('first-entry', t('What if the list is empty?', 'Что делать с пустым списком?'), 'match cons wildcard option',
       t('A list has two possible shapes, empty or one head followed by a tail. Match them using `[]` and `x :: xs`. Write `_` for a part you will ignore. Here we keep only the head. A final `?` is part of the function name and often suggests a possible missing result. The type tells us for sure.\n\nAn empty list returns `none`. Try a list whose first element is zero.',
         'Список либо пуст, либо состоит из головы и хвоста. Их образцы — `[]` и `x :: xs`. Для ненужной части напишите `_`. Здесь нам нужна только голова. Знак `?` в конце входит в имя функции и часто намекает, что результат может отсутствовать. Точный ответ даёт тип.\n\nПустой список даёт `none`. Попробуем список с нулём в начале.'),
       'def firstEntry? (xs : List Nat) : Option Nat :=\n  match xs with\n  | [] => none\n  | x :: _ => some x\n#eval firstEntry? [0, 6]',
       read(t('What exactly does this call return?', 'Что именно вернёт этот вызов?'),
            t('Check whether the list has a head.', 'Проверьте, есть ли у списка голова.'),
            t('Substitute the first entry for `x` without dropping the wrapper.', 'Подставьте первый элемент вместо `x`, сохранив оболочку.'),
            option('some 0', t('The nonempty pattern finds zero and returns it as a present result.', 'Образец непустого списка находит ноль и возвращает его как имеющееся значение.')),
            option('none', t('The list contains two entries.', 'В списке два элемента.')),
            option('0', t('The return type is `Option Nat`, so the zero must be wrapped.', 'У результата тип `Option Nat`, поэтому ноль нужно поместить в оболочку.'))),
       choose(t('Keep the whole tail of a nonempty list and ignore its head. Choose a branch returning a list.', 'Сохраните весь хвост непустого списка, пропустив голову. Выберите ветвь, возвращающую список.'),
              t('Recall which side of `::` holds the list.', 'Вспомните, с какой стороны от `::` стоит список.'),
              t('Name the right side and return that name.', 'Дайте имя правой части и верните его.'),
              option('| _ :: rest => rest', t('This skips exactly one element.', 'Здесь пропускается ровно один элемент.')),
              option('| x :: _ => x', t('This keeps just the head.', 'Здесь сохраняется только голова.')),
              option('| _ :: rest => []', t('This discards the remaining entries too.', 'Здесь отбрасываются и остальные элементы.'))),
       check='example : firstEntry? [0, 6] = some 0 := rfl\nexample : firstEntry? [] = none := rfl')

term('recursion', 'f xs', t('Structural recursion', 'Структурная рекурсия'),
     t('A definition can call itself on a smaller part of its input. Find the case with no recursive call and trace back from there.',
       'Определение может вызывать себя на меньшей части входных данных. Найдите случай без рекурсивного вызова и проследите вычисление обратно.'),
     '| _ :: xs => 1 + countItems xs', t('The call consumes the tail, which has one fewer entry.', 'В вызов передаётся хвост, где на один элемент меньше.'))
lesson('recursive', t('Follow the smaller call', 'Следим за вызовом на меньшем списке'), 'recursion match cons',
       t('A recursive definition uses itself. Here `countItems [7]` becomes `1 + countItems []`. The empty case gives zero, so the result is one.\n\nWhy does this stop? Each call receives the tail, which has one fewer entry. Lean can see this decrease directly. Other recursive definitions may need a separate termination argument.',
         'Рекурсивное определение использует само себя. Здесь `countItems [7]` превращается в `1 + countItems []`. Для пустого списка получаем ноль, значит результат равен единице.\n\nПочему вычисление закончится? Каждый вызов получает хвост, где на один элемент меньше. Lean видит это уменьшение напрямую. Для других рекурсивных определений может понадобиться отдельное обоснование завершения.'),
       'def countItems (xs : List Nat) : Nat :=\n  match xs with\n  | [] => 0\n  | _ :: rest => 1 + countItems rest\n#eval countItems [4, 4, 9]',
       read(t('What is the first step after matching this input?', 'Каков первый шаг после сопоставления этого аргумента?'),
            t('Remove exactly one head, even if values repeat.', 'Уберите ровно одну голову, даже если значения повторяются.'),
            t('The tail begins with the second four.', 'Хвост начинается со второй четвёрки.'),
            option('1 + countItems [4, 9]', t('The first four contributes one to the count and leaves two elements.', 'Первая четвёрка даёт единицу при подсчёте, и остаются два элемента.')),
            option('4 + countItems [4, 9]', t('The rule counts entries. It ignores the value of each head.', 'Правило считает элементы. Значение каждой головы игнорируется.')),
            option('1 + countItems [9]', t('This would remove both fours in one step.', 'Здесь обе четвёрки убраны за один шаг.'))),
       fill(t('Enter the final count as one decimal digit.', 'Впишите итоговое количество одной десятичной цифрой.'),
            'example : countItems [4, 4, 9] = ___ := rfl', '3',
            t('Continue until you reach an empty tail.', 'Продолжайте до пустого хвоста.'),
            t('Each nonempty call contributes one. The empty call contributes zero.', 'Каждый непустой вызов даёт единицу, а пустой — ноль.'),
            t('There are three entries, including both copies of four.', 'Здесь три элемента с учётом обеих четвёрок.')),
       independent=True, check='example : countItems [4, 4, 9] = 3 := rfl')


chapter('types', t('Read richer types', 'Читаем более сложные типы'),
        t('Follow type parameters, records and alternatives. Recognize inputs that Lean fills in for you.',
          'Разберём параметры типов, записи и альтернативы. Узнаем, какие аргументы Lean подставляет сам.'), 'definition')

term('universe', 'Type', t('Universe of types', 'Универсум типов'),
     t('Ordinary data types such as `Nat` and `Bool` belong to `Type`, also written `Type 0`. Each universe belongs to the next larger one.',
       'Обычные типы данных вроде `Nat` и `Bool` принадлежат `Type`, который также пишут `Type 0`. Каждый универсум принадлежит следующему, более высокому.'),
     '#check Type', t('Lean reports `Type : Type 1`. In generic code `Type u` uses a level parameter.', 'Lean сообщает `Type : Type 1`. В общем коде в `Type u` используется параметр уровня.'))
term('generic', '(α : Type)', t('Type parameter', 'Параметр типа'),
     t('A type can itself be a function input. The Greek letter `α` is an ordinary name that often stands for a type.',
       'Аргументом функции может быть сам тип. Греческая буква `α` — обычное имя, часто обозначающее тип.'),
     'def keep (α : Type) (x : α) : α := x', t('The first argument fixes the type of both input and result.', 'Первый аргумент определяет тип и входного значения, и результата.'))
lesson('type-argument', t('Pass a type first', 'Сначала передаём тип'), 'generic universe type',
       t('Numbers have types, and types themselves have types. Both `Nat` and `Bool` belong to the universe `Type`. Lean places `Type` in `Type 1`, the next universe up. In larger examples you may see a variable level in `Type u`.\n\nA function can take a type as an argument. In `keep Nat 3`, first replace `α` with `Nat`. Then the input and result both have type `Nat`.',
         'У чисел есть типы, и у самих типов тоже есть типы. И `Nat`, и `Bool` принадлежат универсуму `Type`. Сам `Type` Lean помещает в следующий универсум `Type 1`. В более сложных примерах встречается переменный уровень в `Type u`.\n\nФункция может принимать тип как аргумент. В `keep Nat 3` сначала замените `α` на `Nat`. Тогда и у аргумента, и у результата тип `Nat`.'),
       '#check Nat\n#check Type\ndef keep (α : Type) (x : α) : α := x\n#check keep Bool false',
       read(t('What is the type of the value returned by the last call?', 'Каков тип значения, возвращаемого последним вызовом?'),
            t('Find the type supplied before the value.', 'Найдите тип, переданный перед значением.'),
            t('Substitute it for the final `α`.', 'Подставьте его вместо последней `α`.'),
            option('Bool', t('The returned value is `false`, of type `Bool`.', 'Возвращается значение `false` типа `Bool`.')),
            option('Type', t('This is the type of the first argument itself.', 'Это тип самого первого аргумента.')),
            option('Nat', t('The call in the last line uses a different type.', 'В последней строке передан другой тип.'))),
       choose(t('Use `keep` to return the list `[2, 3]` of natural numbers.', 'С помощью `keep` верните список натуральных чисел `[2, 3]`.'),
              t('The first argument should describe the whole list.', 'Первый аргумент должен описывать весь список.'),
              t('Group the list type as one argument.', 'Поместите тип списка в скобки как один аргумент.'),
              option('keep (List Nat) [2, 3]', t('The value has exactly the supplied list type.', 'Значение имеет именно указанный тип списка.')),
              option('keep Nat [2, 3]', t('This asks for a single number as the second argument.', 'Здесь вторым аргументом должно быть одно число.')),
              option('keep [2, 3] (List Nat)', t('The value is in the position reserved for a type.', 'Значение стоит в позиции, предназначенной для типа.'))),
       check='example : Bool := keep Bool false\nexample : keep (List Nat) [2, 3] = [2, 3] := rfl')

term('implicit', '{α : Type}', t('Implicit argument', 'Неявный аргумент'),
     t('Braces tell Lean to try to infer the input. An explicit named argument uses `(α := Nat)`. Prefixing a name with `@` exposes implicit argument positions.',
       'Фигурные скобки предлагают Lean вывести аргумент. Явно указать его по имени можно через `(α := Nat)`. Знак `@` перед именем открывает позиции неявных аргументов.'),
     'def same {α : Type} (x : α) : α := x', t('In `same true`, the Boolean value determines `α`.', 'В `same true` логическое значение определяет `α`.'))
lesson('implicit-input', t('An argument you cannot see', 'Аргумент, которого не видно'), 'implicit generic list',
       t('Change parentheses to braces around the type parameter. In `same true`, Lean infers `α` from the value. You can also name the parameter, as in `same (α := Bool) true`, or expose all positions with `@same Bool true`. All three calls return the same value.\n\nThe second call below supplies a type explicitly because an empty list gives little information.',
         'Поменяем круглые скобки вокруг параметра типа на фигурные. В `same true` Lean выводит `α` по значению. Можно указать параметр по имени, как в `same (α := Bool) true`, либо открыть все позиции с помощью `@same Bool true`. Все три вызова возвращают одно значение.\n\nВо втором вызове ниже тип указан явно, ведь пустой список даёт мало информации.'),
       'def same {α : Type} (x : α) : α := x\n#check same [true, false]\n#check same (α := List Nat) []',
       read(t('Which type is inferred for `α` in the first call?', 'Какой тип выведен для `α` в первом вызове?'),
            t('Look at the entire explicit argument.', 'Посмотрите на весь явный аргумент.'),
            t('The entries are flags, and the argument is their list.', 'Элементы — флаги, а аргумент — их список.'),
            option('List Bool', t('The variable stands for the whole list type.', 'Переменная обозначает тип всего списка.')),
            option('Bool', t('This describes one entry only.', 'Это тип лишь одного элемента.')),
            option('List Nat', t('This is the type specified in the second call.', 'Этот тип указан во втором вызове.'))),
       fill(t('Enter the name of the implicit type parameter from the definition.', 'Вставьте имя неявного параметра типа из определения.'),
            'same (___ := Bool) false', 'α',
            t('Find the binder in braces.', 'Найдите параметр в фигурных скобках.'),
            t('Use the Greek letter to the left of the colon.', 'Возьмите греческую букву слева от двоеточия.'),
            t('The named argument fixes the type to `Bool`.', 'Именованный аргумент задаёт тип `Bool`.'), ['α', 'β', 'x']),
       check='example : List Bool := same [true, false]\nexample : List Nat := same (α := List Nat) []\nexample : @same Bool true = true := rfl')

term('structure', 'structure', t('Record type', 'Тип записи'),
     t('A structure groups named fields into one value. After `where` read the field names and their types in order.',
       'Структура объединяет именованные поля в одном значении. После `where` прочитайте по порядку имена полей и их типы.'),
     'structure Point where\n  x : Nat\n  y : Nat', t('A point carries two coordinates.', 'Точка содержит две координаты.'))
term('field', 'p.x', t('Field projection', 'Проекция поля'),
     t('A dot can select a field from a record. Lean can also use dot notation to apply a suitable function to a value.',
       'Точка позволяет выбрать поле записи. В Lean точечная запись также может обозначать применение подходящей функции к значению.'),
     'p.x', t('For a point `p`, select its first coordinate.', 'Для точки `p` выбираем первую координату.'))
lesson('records', t('Several fields, one value', 'Несколько полей, одно значение'), 'structure field type',
       t('The command `structure` creates a type with named fields. Read the indented declarations after `where` as a checklist for building a value. In a record literal, braces enclose field assignments. The dot selects a field. For instance, `pass.active` reads the flag stored in `pass`.',
         'Команда `structure` создаёт тип с именованными полями. Объявления с отступом после `where` перечисляют всё необходимое для построения значения. Значения полей перечисляют в фигурных скобках. Точка выбирает поле. Например, `pass.active` читает флаг, хранящийся в `pass`.'),
       'structure Pass where\n  code : Nat\n  active : Bool\n\ndef pass : Pass :=\n  { code := 7, active := true }\n#eval pass.code',
       read(t('Which value is displayed?', 'Какое значение выводится?'),
            t('Look to the right of the dot.', 'Посмотрите направо от точки.'),
            t('Find that field in the record literal.', 'Найдите это поле в записи значения.'),
            option('7', t('The field `code` stores the number seven.', 'Поле `code` хранит число семь.')),
            option('true', t('That is the value of the other field.', 'Это значение другого поля.')),
            option('Nat', t('This is the field type. Evaluation returns its value.', 'Это тип поля. При вычислении получается его значение.'))),
       fill(t('Select the Boolean field by its exact name.', 'Выберите логическое поле по его точному имени.'),
            '#eval pass.___', 'active',
            t('Check the field types in the structure.', 'Проверьте типы полей в структуре.'),
            t('Use the name before `: Bool`.', 'Возьмите имя перед `: Bool`.'),
            t('The projection gives `true` for this record.', 'Для этой записи проекция даёт `true`.')),
       check='#guard pass.code == 7\n#guard pass.active')

term('inductive', 'inductive', t('Inductive type', 'Индуктивный тип'),
     t('Constructors describe how to build values. Each alternative may have its own arguments. Recursive constructors may contain smaller values of the same type.',
       'Конструкторы описывают способы построить значения. У каждого варианта могут быть свои аргументы. Рекурсивные конструкторы могут содержать меньшие значения того же типа.'),
     'inductive Light where\n  | red\n  | green', t('A light is either `Light.red` or `Light.green`.', 'Сигнал бывает либо `Light.red`, либо `Light.green`.'))
lesson('alternatives', t('One of several shapes', 'Один из нескольких вариантов'), 'inductive match option',
       t('A record contains all its fields together. An `inductive` declaration can instead give alternative ways to construct a value. Here `Reply.empty` needs no argument and `Reply.found 3` carries a number. The dot in those names identifies the type the constructors belong to.\n\nThe two branches handle the two possible shapes, just as for `Option Nat`.',
         'Запись содержит все свои поля сразу. Объявление `inductive` позволяет задать альтернативные способы построения значения. Здесь `Reply.empty` не требует аргументов, а `Reply.found 3` содержит число. Точка в именах указывает, какому типу принадлежат конструкторы.\n\nДве ветви обрабатывают два возможных варианта, как и для `Option Nat`.'),
       'inductive Reply where\n  | empty\n  | found (n : Nat)\n\ndef valueOf (r : Reply) : Nat :=\n  match r with\n  | Reply.empty => 0\n  | Reply.found n => n\n#eval valueOf (Reply.found 7)',
       read(t('What does the second constructor carry?', 'Что хранит второй конструктор?'),
            t('Read the declaration before the matching function.', 'Сначала прочитайте объявление перед функцией разбора.'),
            t('Look for the binder after `found`.', 'Найдите параметр после `found`.'),
            option(t('One natural number', 'Одно натуральное число'), t('The binder `(n : Nat)` supplies exactly one number.', 'Параметр `(n : Nat)` задаёт ровно одно число.')),
            option(t('A list of numbers', 'Список чисел'), t('There is no list type in that binder.', 'В параметре нет типа списка.')),
            option(t('No data', 'Никаких данных'), t('That describes the constructor `Reply.empty`.', 'Так устроен конструктор `Reply.empty`.'))),
       choose(t('Build a reply that explicitly reports finding zero.', 'Создайте ответ, который явно сообщает, что найден ноль.'),
              t('Keep the distinction between finding and missing.', 'Сохраните различие между находкой и отсутствием.'),
              t('Supply a number to the constructor with an argument.', 'Передайте число конструктору с аргументом.'),
              option('Reply.found 0', t('This constructor preserves the fact that zero was found.', 'Этот конструктор сохраняет информацию о том, что ноль найден.')),
              option('Reply.empty', t('The numeric projection would agree, but the reply says nothing was found.', 'Числовой результат совпадёт, но ответ означает, что ничего не найдено.')),
              option('valueOf (Reply.found 0)', t('This computes a number and loses the reply structure.', 'Получается число, а структура ответа теряется.'))),
       check='#guard valueOf (Reply.found 7) == 7\nexample : Reply.found 0 ≠ Reply.empty := by intro h; cases h')

term('dependent', 'Fin n', t('Dependent type', 'Зависимый тип'),
     t('A type may depend on a value. An element of `Fin n` stores a natural number together with a proof that it is strictly below `n`.',
       'Тип может зависеть от значения. Элемент `Fin n` хранит натуральное число и доказательство того, что оно строго меньше `n`.'),
     'Fin 3', t('The possible numbers are zero, one and two.', 'Возможные числа — ноль, один и два.'))
lesson('dependent-type', t('A bound inside the type', 'Граница внутри типа'), 'dependent hypothesis structure',
       t('A type can mention an earlier value. The type `Fin n` contains numbers from zero up to, but excluding, `n`. Its fields store a number and a proof of its bound. Thus `Fin 3` allows zero, one and two.\n\nAngle brackets can supply the fields in order. In this definition the caller already provides the required evidence as `h`.',
         'В типе можно использовать более раннее значение. Тип `Fin n` содержит числа от нуля до `n`, не включая верхнюю границу. Его поля хранят число и доказательство ограничения. Так, `Fin 3` допускает ноль, один и два.\n\nВ угловых скобках можно передать поля по порядку. В этом определении вызывающая сторона уже даёт нужное доказательство `h`.'),
       'def indexOf (n k : Nat) (h : k < n) : Fin n :=\n  ⟨k, h⟩',
       read(t('If `n` is four, which value of `k` permits the required proof?', 'Если `n` равно четырём, при каком значении `k` возможно нужное доказательство?'),
            t('Look at the strict comparison in the last binder.', 'Посмотрите на строгое сравнение в последнем параметре.'),
            t('The stored number must be below four.', 'Хранимое число должно быть меньше четырёх.'),
            option('3', t('A proof of `3 < 4` lets the pair inhabit `Fin 4`.', 'С доказательством `3 < 4` пара имеет тип `Fin 4`.')),
            option('4', t('The upper endpoint is excluded.', 'Верхняя граница исключена.')),
            option('5', t('Five exceeds the bound.', 'Пять превышает границу.'))),
       check='example : Fin 4 := indexOf 4 3 (by decide)')

term('instance', '[Inhabited α]', t('Type class instance', 'Экземпляр класса типов'),
     t('Square brackets request an instance. Lean searches for a value of the indicated class, which supplies the relevant data or operations.',
       'Квадратные скобки запрашивают экземпляр. Lean ищет значение указанного класса, которое предоставляет нужные данные или операции.'),
     'def fallback {α : Type} [Inhabited α] : α := default',
     t('The class `Inhabited` supplies a designated value of the chosen type.', 'Класс `Inhabited` предоставляет выделенное значение выбранного типа.'))
lesson('instances', t('Where does the default come from?', 'Откуда берётся значение по умолчанию?'), 'instance implicit option',
       t('A type class describes information that Lean can look up. For example, an instance of `Inhabited α` supplies a chosen value `default` of type `α`. Square brackets ask Lean to find such an instance. Braces around `α` ask Lean to infer the type itself.\n\nFor the usual natural numbers the default is zero. A different type can have a different default.',
         'Класс типов описывает сведения, которые Lean может найти автоматически. Например, экземпляр `Inhabited α` предоставляет выбранное значение `default` типа `α`. Квадратные скобки просят Lean найти такой экземпляр. Фигурные скобки вокруг `α` просят вывести сам тип.\n\nДля обычных натуральных чисел значение по умолчанию — ноль. У другого типа оно может быть другим.'),
       'def recover {α : Type} [Inhabited α]\n    (item : Option α) : α :=\n  match item with\n  | some x => x\n  | none => default\n#eval recover (none : Option Nat)',
       read(t('What supplies a result in the absent case?', 'Что даёт результат в случае отсутствия?'),
            t('Follow the branch for `none`.', 'Проследите ветвь для `none`.'),
            t('Which binder provides a value of the chosen type?', 'Какой параметр предоставляет значение выбранного типа?'),
            option(t('The class instance', 'Экземпляр класса'), t('The selected instance supplies `default`, here zero.', 'Выбранный экземпляр предоставляет `default`, здесь это ноль.')),
            option(t('A number hidden inside `none`', 'Число, спрятанное внутри `none`'), t('The absent constructor carries no number.', 'Конструктор отсутствия не содержит числа.')),
            option(t('The name `x` from the other case', 'Имя `x` из другого случая'), t('That name is local to the present branch.', 'Это имя доступно только в ветви присутствующего значения.'))),
       choose(t('Ask Lean to find the default-value instance for `α`.', 'Попросите Lean найти экземпляр со значением по умолчанию для `α`.'),
              t('Find the bracket style used for class search.', 'Найдите вид скобок для поиска экземпляра класса.'),
              t('The class name and its type argument go inside square brackets.', 'Имя класса и аргумент типа помещаются в квадратные скобки.'),
              option('[Inhabited α]', t('This requests the needed instance.', 'Так запрашивается нужный экземпляр.')),
              option('{α : Type}', t('This introduces the type itself.', 'Здесь вводится сам тип.')),
              option('(x : α)', t('This asks the caller for an explicit value.', 'Здесь вызывающая сторона должна явно передать значение.'))),
       independent=True, check='#guard recover (none : Option Nat) == 0\n#guard recover (some 6) == 6')


chapter('context', t('Read the surrounding file', 'Читаем окружающий код'),
        t('Resolve names and hidden parameters. Check exactly which assumptions a proof uses.',
          'Разберём имена и скрытые параметры. Проверим, какие предположения использует доказательство.'), 'context')

term('import', 'import', t('Module import', 'Импорт модуля'),
     t('Near the beginning of a file this makes declarations from another module available. A module may itself import other modules.',
       'В начале файла эта команда делает доступными объявления из другого модуля. Модуль может сам импортировать другие модули.'),
     'import Std', t('Load the Lean standard library module `Std`.', 'Загружаем модуль стандартной библиотеки Lean `Std`.'))
term('namespace', 'namespace', t('Namespace', 'Пространство имён'),
     t('A namespace groups names under a shared prefix. The command `open` can make shorter spellings available without changing the declarations.',
       'Пространство имён объединяет имена общим префиксом. Команда `open` позволяет использовать короткую запись, не меняя сами объявления.'),
     'namespace Bus\ndef fare := 5\nend Bus', t('The qualified name is `Bus.fare`.', 'Полное имя — `Bus.fare`.'))
lesson('qualified', t('Find the longer name', 'Находим полное имя'), 'namespace import def',
       t('At the top of a file, `import Std` makes a library module available. A `namespace` organizes names. Until `end`, new declarations get a common prefix. Outside that region you can write the longer name or use `open` to bring short names into scope.\n\nHere a dot joins a namespace and a name. The characters `--` start a comment that Lean ignores up to the end of that line.',
         'В начале файла `import Std` делает доступным библиотечный модуль. Команда `namespace` упорядочивает имена. До `end` новые объявления получают общий префикс. За пределами этой области можно писать полное имя или сделать короткие имена доступными через `open`.\n\nЗдесь точка соединяет пространство имён с именем. Знаки `--` открывают комментарий, который Lean пропускает до конца строки.'),
       'import Std\nnamespace Bus\ndef fare : Nat := 5  -- 2026\nend Bus\n#check Bus.fare\nopen Bus\n#eval fare',
       read(t('Which declaration does the final line use?', 'Какое объявление используется в последней строке?'),
            t('Find the nearest opened namespace.', 'Найдите ближайшее открытое пространство имён.'),
            t('Look for the short name inside the region ending at `end Bus`.', 'Найдите короткое имя в области, заканчивающейся на `end Bus`.'),
            option('Bus.fare', t('Opening `Bus` makes its fare available by the short name. It evaluates to five.', 'После открытия `Bus` тариф доступен по короткому имени. Он равен пяти.')),
            option('Std.fare', t('Importing a module does not place later definitions inside its namespace.', 'Импорт модуля не помещает последующие определения в его пространство имён.')),
            option('2026', t('The digits after `--` belong to a comment.', 'Цифры после `--` относятся к комментарию.'))),
       fill(t('Complete the qualified name with the exact namespace from the excerpt.', 'Допишите полное имя, взяв точное название пространства имён из примера.'),
            '#check ___.fare', 'Bus',
            t('Find the region where the fare was defined.', 'Найдите область, где определён тариф.'),
            t('Copy the capitalized name following `namespace`.', 'Скопируйте имя с заглавной буквы после `namespace`.'),
            t('The longer name also works before opening the namespace.', 'Полное имя работает и до открытия пространства имён.')),
       check='#guard fare == 5')

term('section', 'variable', t('Section variable', 'Переменная раздела'),
     t('A section lets several declarations share local parameters. A definition can acquire parameters from its surrounding context. Inspect the resulting type after `end`.',
       'В разделе несколько объявлений могут использовать общие локальные параметры. Определение может получить параметры из окружения. Проверьте итоговый тип после `end`.'),
     'section\nvariable (a : Nat)\ndef addTo (n : Nat) := n + a\nend', t('Outside this section, `addTo 2 3` computes five.', 'Вне раздела вычисление `addTo 2 3` даёт пять.'))
lesson('variables', t('A parameter from earlier lines', 'Параметр из предыдущих строк'), 'section binder predicate',
       t('The command `section` starts a local region. A `variable` line introduces parameters shared by declarations there. For a definition like this one, Lean includes the section variables it needs. After `end`, inspect the full type with `#check`.\n\nThe body below mentions `limit`, so the resulting predicate takes the limit first. The unrelated flag is unused.',
         'Команда `section` открывает локальную область. Строка `variable` вводит общие параметры объявлений этой области. Для такого определения Lean включает нужные ему переменные раздела. После `end` проверьте полный тип через `#check`.\n\nТело ниже использует `limit`, поэтому получившийся предикат сначала принимает границу. Посторонний флаг не используется.'),
       'section\nvariable (limit : Nat) (flag : Bool)\ndef Below (n : Nat) : Prop := n < limit\nend\n#check Below\n#check Below 8 3',
       read(t('Which comparison does the final call describe?', 'Какое сравнение описывает последний вызов?'),
            t('Recover the earlier parameter before reading the local binder.', 'Восстановите более ранний параметр перед чтением локального.'),
            t('The first argument sets the limit. The second sets the number.', 'Первый аргумент задаёт границу, второй — число.'),
            option('3 < 8', t('Substitution in `n < limit` places three on the left.', 'При подстановке в `n < limit` тройка оказывается слева.')),
            option('8 < 3', t('This exchanges the limit and the tested number.', 'Здесь граница и проверяемое число переставлены.')),
            option('3 ≤ 8', t('The definition uses a strict comparison.', 'Определение использует строгое сравнение.'))),
       choose(t('Use `Below` to express that six is strictly below ten.', 'С помощью `Below` выразите, что шесть строго меньше десяти.'),
              t('Find the parameter that comes from the section.', 'Найдите параметр, пришедший из раздела.'),
              t('Supply the limit before the tested value.', 'Передайте границу перед проверяемым значением.'),
              option('Below 10 6', t('This expands to `6 < 10`.', 'Запись раскрывается в `6 < 10`.')),
              option('Below 6 10', t('This puts ten below six.', 'Здесь десять меньше шести.')),
              option('Below 10 true 6', t('The unused flag did not become an argument of this definition.', 'Неиспользуемый флаг не стал аргументом этого определения.'))),
       check='example : Below 8 3 ↔ 3 < 8 := Iff.rfl')

term('opaque', 'opaque', t('Opaque declaration', 'Непрозрачное объявление'),
     t('An opaque declaration can have executable code while keeping the body closed to definitional reduction in proofs.',
       'У непрозрачного объявления может быть исполняемый код, хотя при проверке определительного равенства в доказательствах его тело не раскрывается.'),
     'opaque feeCode : Nat := 4', t('Evaluation can run the code. A proof cannot simply unfold this name as an ordinary definition.', 'Код можно выполнить. В доказательстве это имя нельзя просто раскрыть как обычное определение.'))
lesson('opacity', t('Running code and proving an equality', 'Вычисление и доказательство равенства'), 'opaque eval rfl',
       t('For an ordinary definition such as `def openCode := 4`, the proof `rfl` can establish `openCode = 4`. With `opaque`, Lean checks the body against the declared type but keeps it closed during the comparison used by `rfl`. Executable code can still run.\n\nWhen reading an interface, look for accompanying theorems that describe the behavior you need.',
         'Для обычного определения вроде `def openCode := 4` доказательство `rfl` устанавливает `openCode = 4`. С `opaque` Lean проверяет соответствие тела объявленному типу, но не раскрывает его при сравнении, используемом в `rfl`. Исполняемый код по-прежнему может работать.\n\nЧитая интерфейс, ищите сопутствующие теоремы, описывающие нужное поведение.'),
       'opaque feeCode : Nat := 4\n#eval feeCode\n#check (feeCode = 4)',
       read(t('What evidence do these lines provide?', 'Что позволяют установить эти строки?'),
            t('Distinguish evaluation from a checked proof.', 'Различайте вычисление и проверенное доказательство.'),
            t('The last command checks only the type of the claim.', 'Последняя команда проверяет только тип утверждения.'),
            option(t('Evaluation prints four. The equality is stated.', 'Вычисление выводит четыре. Равенство сформулировано.'), t('The output shows a computation. No proof of the equality is supplied here.', 'В выводе видно вычисление. Доказательство равенства здесь не приведено.')),
            option(t('The last command proves the equality.', 'Последняя команда доказывает равенство.'), t('A type query accepts a meaningful proposition even without a proof.', 'Запрос типа принимает осмысленное высказывание и без доказательства.')),
            option(t('The code cannot run.', 'Код не может выполняться.'), t('Opacity restricts unfolding during proof checking. Here the body can execute.', 'Непрозрачность ограничивает раскрытие при проверке доказательства. Здесь тело исполнимо.'))),
       check='example : Prop := feeCode = 4')

term('axiom', 'axiom', t('Assumed statement', 'Принятое предположение'),
     t('An axiom introduces a declaration without a proof or definition. The command `#print axioms` lists axiom dependencies of a declaration, including indirect ones.',
       'Аксиома вводит объявление без доказательства или определения. Команда `#print axioms` перечисляет аксиомы, от которых зависит объявление, включая косвенные зависимости.'),
     'axiom lowFee : feeCode ≤ 9', t('This bound is assumed. Look for the reason it is trusted.', 'Ограничение принято как предположение. Выясните, на чём основано доверие к нему.'))
lesson('assumptions', t('What does the proof rely on?', 'На что опирается доказательство?'), 'axiom hypothesis theorem',
       t('A local hypothesis appears among a theorem’s inputs. An `axiom` can supply a fact globally without proving it. A later theorem may then depend on it even if that dependence is invisible in the theorem’s type. Use `#print axioms` to inspect dependencies.\n\nAlso watch for `sorry`, a placeholder Lean accepts with a warning. A proof that depends on it still has a gap. The following file deliberately assumes a bound.',
         'Локальная гипотеза видна среди аргументов теоремы. С помощью `axiom` можно принять факт глобально без доказательства. Последующая теорема может зависеть от него, даже если по типу теоремы этого не видно. Для проверки зависимостей служит `#print axioms`.\n\nОбращайте внимание и на `sorry` — заглушку, которую Lean принимает с предупреждением. В зависящем от неё доказательстве остаётся пробел. Ниже мы намеренно принимаем ограничение без доказательства.'),
       'axiom lowFee : feeCode ≤ 9\ntheorem copiedBound : feeCode ≤ 9 := lowFee\n#print axioms copiedBound',
       read(t('What should a reviewer record about `copiedBound`?', 'Что следует отметить при проверке `copiedBound`?'),
            t('Trace the name used in the theorem body.', 'Проследите происхождение имени из тела теоремы.'),
            t('The first line supplies a fact without a proof.', 'Первая строка даёт факт без доказательства.'),
            option(t('Its proof uses the assumption `lowFee`.', 'Доказательство использует предположение `lowFee`.'), t('Lean checks the use of the axiom. The axiom itself needs independent justification.', 'Lean проверяет применение аксиомы. Самой аксиоме нужно независимое обоснование.')),
            option(t('The bound was proved by computation alone.', 'Ограничение доказано одним вычислением.'), t('The body directly uses an axiom.', 'В теле напрямую используется аксиома.')),
            option(t('The caller must pass a number and a proof.', 'При вызове нужно передать число и доказательство.'), t('The theorem contains no such parameters.', 'В теореме нет таких параметров.'))),
       choose(t('Inspect the axiom dependencies of the earlier theorem `bumpRule`.', 'Проверьте, от каких аксиом зависит предыдущая теорема `bumpRule`.'),
              t('Choose a command that inspects dependencies.', 'Выберите команду для проверки зависимостей.'),
              t('Name the theorem you are reviewing after the command.', 'После команды укажите имя проверяемой теоремы.'),
              option('#print axioms bumpRule', t('This asks for the assumptions behind the specified theorem.', 'Так мы узнаём предположения, лежащие в основе указанной теоремы.')),
              option('#check bumpRule', t('This reports the type of the theorem.', 'Так мы узнаём тип теоремы.')),
              option('#print axioms copiedBound', t('This inspects a different theorem.', 'Здесь проверяется другая теорема.'))),
       independent=True, check='#print axioms bumpRule')


chapter('project', t('Read a small payment system', 'Разбираем небольшую платёжную систему'),
        t('Trace a purchase, then audit what its theorems cover. Try explaining each claim before opening the questions.',
          'Проследим за покупкой и проверим, что гарантируют теоремы. Перед вопросами попробуйте объяснить каждое утверждение своими словами.'), 'project')

term('decision', 'if P then', t('Decidable condition', 'Разрешимое условие'),
     t('Lean can branch on a proposition when it can obtain a decision procedure for it. Comparisons of natural numbers have such procedures.',
       'В Lean можно ветвиться по высказыванию, если доступен способ решить, истинно ли оно. У сравнений натуральных чисел есть такие процедуры.'),
     'if 3 ≤ 5 then 1 else 0', t('The comparison holds, so this expression returns one.', 'Сравнение верно, поэтому выражение возвращает единицу.'))
lesson('purchase', t('Follow a purchase', 'Следим за покупкой'), 'structure field decision option',
       t('A wallet stores a natural number of credits. The function below receives a wallet and a cost. Its result is optional. A condition in `if` may be a proposition when Lean has a way to decide it. For example, it can compare two natural numbers.\n\nWith five credits and a cost of two, the result is a new wallet containing three credits, wrapped in `some`. The original value is unchanged. Now try the boundary case.',
         'В кошельке хранится остаток средств в условных единицах. Остаток — натуральное число. Функция ниже получает кошелёк и цену. Результат может отсутствовать. В условии `if` может стоять высказывание, если Lean умеет решить, истинно ли оно. Например, можно сравнить два натуральных числа.\n\nПусть в кошельке пять единиц, а покупка стоит две. Получаем новый кошелёк с тремя единицами в оболочке `some`. Исходное значение не меняется. Теперь проверим граничный случай.'),
       'structure Wallet where\n  credit : Nat\n\ndef spend (w : Wallet) (cost : Nat) : Option Wallet :=\n  if cost ≤ w.credit then\n    some { credit := w.credit - cost }\n  else none\n\ndef purse : Wallet := { credit := 5 }\n#check spend purse 5',
       read(t('What is the value of `spend purse 5`?', 'Каково значение `spend purse 5`?'),
            t('Check the condition before doing any subtraction.', 'Проверьте условие до вычитания.'),
            t('Equality satisfies the condition. Keep the outer result type in view.', 'Равенство удовлетворяет условию. Учитывайте внешний тип результата.'),
            option('some { credit := 0 }', t('Paying the exact balance succeeds and leaves a wallet with zero credits.', 'Оплата на всю доступную сумму проходит, и остаётся кошелёк с нулевым остатком.')),
            option('none', t('Absence is reserved for a cost strictly above the balance.', 'Результат отсутствует только при цене строго выше остатка.')),
            option('0', t('The field becomes zero. The whole result includes both a wallet and an optional wrapper.', 'Поле становится нулём. Весь результат включает кошелёк и оболочку необязательного значения.'))),
       choose(t('Write a call that takes the absent branch for this purse.', 'Запишите вызов, который для данного кошелька выберет ветвь отсутствия результата.'),
              t('Find the balance in the definition of `purse`.', 'Найдите остаток в определении `purse`.'),
              t('Choose a cost greater than the balance.', 'Выберите цену выше остатка.'),
              option('spend purse 6', t('Six exceeds five, so the call returns `none`.', 'Шесть больше пяти, поэтому вызов возвращает `none`.')),
              option('spend purse 5', t('The boundary case succeeds.', 'Граничный случай успешен.')),
              option('spend purse 0', t('Zero is affordable and leaves the balance unchanged.', 'Нулевая цена допустима и не меняет остаток.'))),
       independent=True, check='example : spend purse 5 = some { credit := 0 } := rfl\nexample : spend purse 6 = none := rfl\nexample : spend purse 0 = some purse := rfl')

term('if-proof', 'ite_eq_left', t('Choosing a branch in a proof', 'Выбор ветви в доказательстве'),
     t('Given evidence `h` that a condition holds, `ite_eq_left h` proves the conditional equals its first branch. With evidence of the negation, `ite_eq_right` selects the other branch.',
       'Если `h` доказывает условие, то `ite_eq_left h` доказывает равенство условного выражения его первой ветви. Для доказанного отрицания `ite_eq_right` выбирает другую ветвь.'),
     'ite_eq_left h', t('The expected equality tells Lean which conditional is involved.', 'Ожидаемое равенство указывает Lean, о каком условном выражении идёт речь.'))
lesson('covered', t('Check the success theorem', 'Проверяем теорему об успешной оплате'), 'hypothesis if-proof equality',
       t('Recall that `spend` tests whether the cost is at most the available credit. Separate the inputs, the extra evidence and the promised result. The proof `ite_eq_left h` uses the evidence to select the first branch.\n\nWith five credits and a cost of two, the assumption is satisfied. What about an unaffordable purchase? Read only what this theorem gives you.',
         'Вспомните, что `spend` проверяет, не превышает ли цена доступный остаток. Отделите аргументы, дополнительное доказательство и обещанный результат. Доказательство `ite_eq_left h` использует данное условие для выбора первой ветви.\n\nЕсли в кошельке пять единиц, а покупка стоит две, предположение выполнено. А если денег не хватает? Учитывайте только то, что сообщает эта теорема.'),
       'theorem spend_ok (w : Wallet) (cost : Nat)\n    (h : cost ≤ w.credit) :\n    spend w cost = some { credit := w.credit - cost } :=\n  ite_eq_left h',
       read(t('What does this theorem alone tell you for a balance of five and a cost of six?', 'Что одна эта теорема сообщает при остатке в пять единиц и цене в шесть?'),
            t('Check whether every parameter can be supplied.', 'Проверьте, удастся ли передать все аргументы.'),
            t('The last input would require a proof of `6 ≤ 5`.', 'Для последнего аргумента потребовалось бы доказательство `6 ≤ 5`.'),
            option(t('It gives no result for this case.', 'Она не даёт результата для этого случая.'), t('The premise fails. The definition tells us more here than the success theorem does.', 'Предпосылка не выполнена. Здесь определение сообщает больше, чем теорема об успехе.')),
            option(t('It proves the result is `none`.', 'Она доказывает, что результат равен `none`.'), t('That follows by reading the definition. The theorem only covers affordable purchases.', 'Это следует из определения. Теорема охватывает только доступные покупки.')),
            option(t('It proves a zero balance after payment.', 'Она доказывает нулевой остаток после оплаты.'), t('Natural subtraction stops at zero, but you cannot use this branch unless the assumption holds.', 'Вычитание в натуральных числах останавливается на нуле, но эта ветвь требует выполнения предположения.'))),
       choose(t('Choose the precise premise for a theorem about the other branch, still using `w` and `cost`.', 'Выберите точную предпосылку теоремы о другой ветви, используя те же `w` и `cost`.'),
              t('Ask when the original condition fails.', 'Когда исходное условие ложно?'),
              t('Negate the entire comparison, including its endpoint.', 'Возьмите отрицание всего нестрогого сравнения.'),
              option('(h : ¬ (cost ≤ w.credit))', t('This rules out every affordable purchase.', 'Так исключаются все покупки, на которые хватает средств.')),
              option('(h : w.credit ≤ cost)', t('This would also include exact payment.', 'Так включается и оплата ровно на весь остаток.')),
              option('(h : cost ≠ w.credit)', t('A lower cost also differs from the balance.', 'Более низкая цена тоже отличается от остатка.'))),
       independent=True, check='example : spend purse 2 = some { credit := 3 } := spend_ok purse 2 (by decide)')

lesson('audit', t('Audit the two branches', 'Проверяем обе ветви'), 'not if-proof forall option',
       t('First restate the new theorem in your own words. In `ite_eq_right h`, a proof that the condition fails selects the second branch. Compare this theorem with the previous one, which gives the exact new balance whenever the cost is affordable.\n\nImagine a price equal to the balance, then one credit more. Trace each case through the assumptions. Finally ask what the model leaves out.',
         'Сначала перескажите новую теорему своими словами. В `ite_eq_right h` доказанное отрицание условия выбирает вторую ветвь. Сопоставьте теорему с предыдущей, которая даёт точный новый остаток для любой доступной покупки.\n\nПредставьте цену, равную остатку, а затем на единицу выше. Проверьте предпосылки для каждого случая. Подумайте, чего модель не учитывает.'),
       'theorem spend_no (w : Wallet) (cost : Nat)\n    (h : ¬ (cost ≤ w.credit)) :\n    spend w cost = none :=\n  ite_eq_right h\n\n#print axioms spend_ok\n#print axioms spend_no',
       read(t('Together, what do the two theorems establish?', 'Что устанавливают эти две теоремы вместе?'),
            t('Look for complementary assumptions.', 'Найдите взаимно дополняющие друг друга предпосылки.'),
            t('Every comparison of natural numbers here either holds or fails.', 'Каждое такое сравнение натуральных чисел либо верно, либо ложно.'),
            option(t('They determine the returned value for every wallet and natural cost.', 'Они задают результат для любого кошелька и любой натуральной цены.'), t('The first theorem fixes the successful result. The second fixes the result for all remaining inputs.', 'Первая теорема задаёт успешный результат. Вторая определяет результат для всех остальных аргументов.')),
            option(t('They prove that a real account is updated.', 'Они доказывают изменение реального счёта.'), t('The model describes a returned value. No bank or storage operation appears.', 'Модель описывает возвращаемое значение. Операций с банком или хранилищем здесь нет.')),
            option(t('They leave exact payment unspecified.', 'Они не охватывают оплату ровно на весь остаток.'), t('The success premise includes equality.', 'Условие успеха включает равенство.'))),
       choose(t('State the result of a rejected payment for the five-credit purse and a cost of six.', 'Запишите результат отклонённой оплаты при остатке в пять единиц и цене в шесть.'),
              t('Look for an equality about the whole call.', 'Найдите равенство для всего вызова.'),
              t('Use the result of the branch for insufficient funds.', 'Возьмите результат ветви нехватки средств.'),
              option('spend purse 6 = none', t('This is the conclusion of `spend_no` at those inputs.', 'Это заключение `spend_no` для таких аргументов.')),
              option('spend purse 6 = some purse', t('A returned wallet would indicate success.', 'Возвращённый кошелёк означал бы успех.')),
              option('spend purse 5 = none', t('This describes the wrong cost, which is affordable.', 'Здесь указана другая, доступная цена.'))),
       fill(t('Insert the exact proof name supplied by the last binder.', 'Вставьте точное имя доказательства из последнего параметра.'),
            'example (w : Wallet) (c : Nat)\n    (over : ¬ (c ≤ w.credit)) :\n    spend w c = none := spend_no w c ___', 'over',
            t('A theorem can be applied like a function.', 'Теорему можно применять как функцию.'),
            t('After the wallet and cost, supply the local proof of the negated comparison.', 'После кошелька и цены передайте локальное доказательство отрицания сравнения.'),
            t('The name in this example is `over`, even though the theorem calls its input `h`.', 'В этом примере имя — `over`, хотя в теореме параметр называется `h`.')),
       independent=True, check='example : spend purse 6 = none := spend_no purse 6 (by decide)')




chapter('proofs', t('A first look at game proofs', 'Первый взгляд на доказательства в играх'),
        t('Optional practice reading proof states, small tactics and the goals they leave behind.',
          'Дополнительная практика чтения состояний доказательства, простых тактик и возникающих целей.'), 'proof', optional=True)

term('goal', '⊢', t('Proof goal', 'Цель доказательства'),
     t('In the proof display, the context lists available names and their types. After the turnstile `⊢` comes the statement still to prove.',
       'В окне доказательства контекст перечисляет доступные имена и их типы. После знака `⊢` идёт утверждение, которое осталось доказать.'),
     'n : Nat\nh : n = 2\n⊢ n = 2', t('The hypothesis `h` already proves the goal.', 'Гипотеза `h` уже доказывает цель.'))
term('exact', 'exact', t('Supply a proof', 'Указание доказательства'),
     t('In a proof block started by `by`, the tactic `exact` closes the current goal with a term of the required type.',
       'В блоке доказательства, открытом словом `by`, тактика `exact` закрывает текущую цель термом нужного типа.'),
     'example (P : Prop) (h : P) : P := by\n  exact h', t('The name after `exact` supplies a proof of `P`.', 'Имя после `exact` даёт доказательство `P`.'))
lesson('goal-view', t('Read the proof window', 'Читаем окно доказательства'), 'goal exact hypothesis',
       t('A proof can begin with `by` followed by tactics, instructions that build a proof. Games show the current proof state. Above `⊢` is the context of available names. To its right is the goal. The display below is a snapshot, not a command to type.\n\nFor example, with `h : n = 2` and goal `n = 2`, the tactic `exact h` supplies the required proof. Match the entire goal, including the comparison sign.',
         'Доказательство может начинаться с `by`, за которым идут тактики — инструкции для построения доказательства. В играх показано текущее состояние доказательства. Над `⊢` находится контекст доступных имён. Справа от знака стоит цель. Ниже показано такое состояние. Вводить его как команду не нужно.\n\nНапример, при `h : n = 2` и цели `n = 2` тактика `exact h` даёт нужное доказательство. Сопоставляйте цель целиком, включая знак сравнения.'),
       'n : Nat\nlo : 1 ≤ n\nhi : n < 8\n⊢ n < 8',
       read(t('Which statement still has to be proved?', 'Какое утверждение осталось доказать?'),
            t('Find the turnstile.', 'Найдите знак цели.'),
            t('Read the comparison to the right of `⊢`.', 'Прочитайте сравнение справа от `⊢`.'),
            option('n < 8', t('This is the target, and a matching proof is already available.', 'Это цель, и подходящее доказательство уже есть.')),
            option('1 ≤ n', t('This is the type of the earlier hypothesis `lo`.', 'Это тип более ранней гипотезы `lo`.')),
            option('Nat', t('This describes the number in the context.', 'Это тип числа из контекста.'))),
       choose(t('Which tactic closes this exact goal?', 'Какая тактика закроет именно эту цель?'),
              t('Search the context for the target statement.', 'Поищите в контексте целевое утверждение.'),
              t('Use the name to the left of the matching colon.', 'Возьмите имя слева от двоеточия с подходящим типом.'),
              option('exact hi', t('The type of `hi` is the whole goal.', 'Тип `hi` совпадает со всей целью.')),
              option('exact lo', t('This proof gives a lower bound.', 'Это доказательство даёт нижнюю границу.')),
              option('exact n', t('A number cannot serve as proof of this inequality.', 'Число не может служить доказательством этого неравенства.'))),
       goal=True, visual='context',
       check='-- The extra hypothesis is intentionally irrelevant to the exercise.\nset_option linter.unusedVariables false in\nexample (n : Nat) (lo : 1 ≤ n) (hi : n < 8) : n < 8 := by\n  trace_state\n  exact hi')

term('intro', 'intro', t('Introduce an input', 'Введение аргумента'),
     t('For a universal statement, name the arbitrary input. For an implication, name a proof of the premise. Continue with the remaining goal.',
       'Для утверждения с квантором всеобщности дайте имя произвольному аргументу. Для импликации дайте имя доказательству посылки. Затем продолжайте с оставшейся целью.'),
     'example (P : Prop) : P → P := by\n  intro h\n  exact h', t('After `intro h`, the context contains `h : P`.', 'После `intro h` в контексте есть `h : P`.'))
lesson('introduce', t('Watch a premise move into context', 'Следим за переходом посылки в контекст'), 'intro exact implies forall',
       t('The tactic `intro` names the next input of the goal. For `∀ n : Nat, n = n`, using `intro n` gives a number and leaves `n = n`. For `P → Q`, using `intro h` gives a proof `h : P` and leaves `Q`.\n\nPause immediately after the first tactic below and describe what remains.',
         'Тактика `intro` даёт имя следующему аргументу цели. Для `∀ n : Nat, n = n` применение `intro n` даёт число и оставляет `n = n`. Для `P → Q` применение `intro h` даёт доказательство `h : P` и оставляет `Q`.\n\nОстановитесь сразу после первой тактики ниже и опишите оставшуюся цель.'),
       'example : ∀ n : Nat, n < 5 → n < 5 := by\n  intro n\n  intro h\n  exact h',
       read(t('What is the goal immediately after `intro n`?', 'Какова цель сразу после `intro n`?'),
            t('Remove only one outer binder.', 'Уберите только один внешний параметр.'),
            t('The proof of the premise has not yet been introduced.', 'Доказательство посылки ещё не введено.'),
            option('n < 5 → n < 5', t('The number is now in context. The whole implication remains.', 'Число уже в контексте. Остаётся вся импликация.')),
            option('n < 5', t('This is the goal after the second introduction.', 'Это цель после второго введения.')),
            option('Nat', t('This is the type of the new local name.', 'Это тип нового локального имени.'))),
       fill(t('Finish with the exact name introduced by the preceding tactic.', 'Завершите доказательство точным именем из предыдущей тактики.'),
            'example (P : Prop) : P → P := by\n  intro given\n  exact ___', 'given',
            t('Find the proof whose type matches the conclusion.', 'Найдите доказательство, тип которого совпадает с заключением.'),
            t('Use the local name after `intro` in this template.', 'Возьмите локальное имя после `intro` в этом шаблоне.'),
            t('The chosen name is local to this proof.', 'Выбранное имя локально для этого доказательства.')),
       check='example (P : Prop) : P → P := by\n  intro given\n  exact given')

term('constructor', 'constructor', t('Build a conjunction', 'Построение конъюнкции'),
     t('On a goal `P ∧ Q`, this tactic leaves two goals. The first asks for `P`, the second for `Q`. A bullet can focus on one goal at a time.',
       'Для цели `P ∧ Q` эта тактика оставляет две цели. Первая требует `P`, вторая — `Q`. Маркер позволяет работать с каждой целью по отдельности.'),
     'constructor\n· exact hp\n· exact hq', t('The proof of each part goes in its own branch.', 'У каждой части своя ветвь доказательства.'))
lesson('split-goals', t('Two goals, two branches', 'Две цели, две ветви'), 'constructor exact and',
       t('On a conjunction, `constructor` splits the work into two goals. For `P ∧ Q`, prove `P` first and `Q` second. Each bullet `·` focuses on one goal. Look at the order in the conclusion below. The assumptions are listed in a different order.',
         'Для конъюнкции `constructor` разделяет работу на две цели. Для `P ∧ Q` сначала докажите `P`, затем `Q`. Каждый маркер `·` выделяет одну цель. Посмотрите на порядок в заключении ниже. Предположения перечислены в другом порядке.'),
       'example (P Q : Prop) (hp : P) (hq : Q) : Q ∧ P := by\n  constructor\n  · exact hq\n  · exact hp',
       read(t('After the first bullet has finished, what remains to prove?', 'Что остаётся доказать после завершения первой ветви?'),
            t('Read the two sides in the order given by the goal.', 'Читайте части в порядке, заданном целью.'),
            t('The first bullet already supplied evidence of `Q`.', 'Первая ветвь уже предоставила доказательство `Q`.'),
            option('P', t('The right side of the conjunction remains, so `hp` finishes the proof.', 'Остаётся правая часть конъюнкции, поэтому `hp` завершает доказательство.')),
            option('Q', t('The first branch has closed this goal.', 'Первой ветвью эта цель уже закрыта.')),
            option('Q ∧ P', t('The original conjunction was split into two smaller goals.', 'Исходная конъюнкция уже разделена на две меньшие цели.'))),
       choose(t('With the same hypotheses, which proof builds `P ∧ Q` in that order?', 'Какое доказательство при тех же гипотезах строит `P ∧ Q` именно в этом порядке?'),
              t('Start by splitting the conjunction.', 'Начните с разделения конъюнкции.'),
              t('The first branch now needs `hp`.', 'Теперь первой ветви нужно `hp`.'),
              option('constructor\n· exact hp\n· exact hq', t('The two proofs match their respective goals.', 'Оба доказательства соответствуют своим целям.')),
              option('constructor\n· exact hq\n· exact hp', t('This order fits the original example rather than the new target.', 'Этот порядок подходит для исходного примера, а у новой цели порядок другой.')),
              option('exact hp', t('This proof supplies only the first component.', 'Так предъявляется только первая часть.'))),
       check='example (P Q : Prop) (hp : P) (hq : Q) : P ∧ Q := by\n  constructor\n  · exact hp\n  · exact hq')

term('rw', 'rw', t('Rewrite by equality', 'Переписывание по равенству'),
     t('With `h : a = b`, the tactic `rw [h]` uses the equality from left to right in the goal. Use `rw [← h]` for the reverse direction.',
       'Если `h : a = b`, тактика `rw [h]` использует равенство слева направо в цели. Для обратного направления пишут `rw [← h]`.'),
     'example (a b : Nat) (h : a = b) : a + 1 = b + 1 := by\n  rw [h]', t('The two sides agree after rewriting, so this tactic closes the goal.', 'После переписывания стороны совпадают, и тактика закрывает цель.'))
lesson('rewrite', t('Use an equality in a goal', 'Применяем равенство в цели'), 'rw equality exact',
       t('If `h : a = b`, then `rw [h]` can replace `a` by `b` in the goal. The square brackets here list rewrite rules. To use the equality backwards, write `rw [← h]`. After rewriting, `rw` also tries `rfl`, which can close the goal.\n\nHere the target is an inequality. Predict the intermediate goal before reading the final line. This habit carries over to the games.',
         'Если `h : a = b`, то `rw [h]` может заменить `a` на `b` в цели. Квадратные скобки здесь содержат список правил переписывания. Для обратного направления пишут `rw [← h]`. После замены `rw` пробует применить `rfl` и так может сразу закрыть цель.\n\nЗдесь цель — неравенство. Предскажите промежуточную цель до чтения последней строки. Это пригодится в играх.'),
       'example (a b : Nat) (h : a = b) (hb : b < 9) :\n    a < 9 := by\n  rw [h]\n  exact hb',
       read(t('What does the goal become just before `exact hb`?', 'Какой станет цель перед `exact hb`?'),
            t('Start with the comparison in the conclusion.', 'Начните со сравнения в заключении.'),
            t('Replace the left side of `h` by its right side inside the goal.', 'Замените в цели левую часть `h` правой.'),
            option('b < 9', t('The new target matches the type of `hb` exactly.', 'Новая цель точно совпадает с типом `hb`.')),
            option('a = b', t('This is the rule being used to change the goal.', 'Это правило, с помощью которого меняется цель.')),
            option('9 < b', t('Rewriting leaves the direction of the comparison unchanged.', 'Переписывание сохраняет направление сравнения.'))),
       choose(t('With `h : a = b` and goal `b < 9`, replace `b` by `a`.', 'При `h : a = b` и цели `b < 9` замените `b` на `a`.'),
              t('Find which side of the equality occurs in the goal.', 'Найдите, какая сторона равенства встречается в цели.'),
              t('The rule must run from right to left.', 'Правило должно идти справа налево.'),
              option('rw [← h]', t('The reverse direction gives the goal `a < 9`.', 'Обратное направление даёт цель `a < 9`.')),
              option('rw [h]', t('This looks for `a`, which the given goal does not contain.', 'Эта запись ищет `a`, которого нет в данной цели.')),
              option('exact h', t('An equality alone does not have the required inequality type.', 'Тип самого равенства не совпадает с требуемым неравенством.'))),
       independent=True,
       check='example (a b : Nat) (h : a = b) (ha : a < 9) : b < 9 := by\n  rw [← h]\n  exact ha')


def build():
    """Return an independent copy so language merging cannot mutate the source."""
    return copy.deepcopy(dict(
        version=1, courseRevision=1, revision='Lean 4.36.0 · 611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9',
        locales=['en', 'ru'], chapters=CHAPTERS, inventory=INVENTORY,
        checkingNotes=t(
            'The examples use Lean 4.36.0. The source includes a companion for checking the excerpts with Lean. A goal display shows the state of a proof. The exercises compare your answers with written choices and short fragments. Try the games to have Lean check your own proofs.',
            'В примерах используется Lean 4.36.0. В исходных материалах есть файл для проверки примеров в Lean. Окно цели показывает состояние доказательства. В упражнениях ответы сверяются с подготовленными вариантами и короткими фрагментами. В играх Lean проверит ваши собственные доказательства.')))


def companion():
    return ('import Std\n\nnamespace ReadingLean\n\n' +
            '\n\n'.join(COMPANION) + '\n\nend ReadingLean\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lean', action='store_true', help='print the companion Lean source')
    args = parser.parse_args()
    print(companion() if args.lean else json.dumps(build(), ensure_ascii=False, indent=2))
