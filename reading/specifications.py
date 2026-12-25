"""World 2: read what a definition or theorem promises. See course.py."""
from authoring import *

world('specifications', t('Read a specification', 'Читаем спецификацию'),
      t('Find the whole claim, the laws inside its inputs and the exact promise about a collection.',
        'Находим всё утверждение, законы внутри его аргументов и точный смысл обещаний о списках.'))

chapter('statements', t('Find the whole statement', 'Находим всё утверждение'),
        t('Separate inputs, evidence, claim and proof. See how far each symbol reaches.',
          'Отделяем данные, доказательства, утверждение и его обоснование. Определяем, на что действует каждый знак.'), 'claims')

term('default', 'x : A := v', t('Default field value', 'Значение поля по умолчанию'),
     t('In a structure declaration, `:=` after a field type gives the value used when a construction leaves that field out.',
       'В объявлении структуры `:=` после типа поля задаёт значение, которое используется, если при построении поле пропущено.'),
     'structure Lamp where\n  watts : Nat\n  on : Bool := false',
     t('A lamp may still be built with `on := true`.', 'Лампу всё равно можно создать с `on := true`.'))
term('update', '{ s with … }', t('Record update', 'Обновление записи'),
     t('Build a new record from an existing one. Listed fields get new values. All other fields are copied.',
       'Строит новую запись на основе существующей. Перечисленные поля получают новые значения, остальные копируются.'),
     'structure Lamp where\n  watts : Nat\n  on : Bool\n\ndef lightUp (s : Lamp) : Lamp := { s with on := true }',
     t('The result has the same `watts` as `s`.', 'У результата то же значение `watts`, что и у `s`.'))
lesson('record-update', t('Copy, then change one field', 'Копируем и меняем одно поле'), 'update default structure field',
       t('You already know records from `Pass`. A field can have a default: when a construction omits `lit`, Lean fills in `false`. The default restricts nothing, because a dial may also be built with `lit := true`.\n\nThe form `{ dark with lit := true }` builds a second record. It copies every field of `dark` except the ones listed. Nothing happens to `dark` itself. Values in Lean do not change.',
         'С записями вы познакомились на примере `Pass`. У поля может быть значение по умолчанию: если при построении пропустить `lit`, Lean подставит `false`. Это ничего не запрещает: можно создать запись и с `lit := true`.\n\nЗапись `{ dark with lit := true }` строит второе значение. Все поля `dark`, кроме перечисленных, копируются. С самим `dark` ничего не происходит: значения в Lean не меняются.'),
       '''structure Dial where
  reading : Nat
  lit : Bool := false

def dark : Dial := { reading := 7 }
def shining : Dial := { dark with lit := true }

#eval shining.reading''',
       read(t('What does the last line print?', 'Что выведет последняя строка?'),
            t('Find out where `shining` gets its reading.', 'Выясните, откуда `shining` берёт показание.'),
            t('The update lists only `lit`. Copy the other field from `dark`.', 'В обновлении указано только поле `lit`. Второе поле скопируйте из `dark`.'),
            option('7', t('`reading` is not listed in the update, so it is copied from `dark`.', 'Поле `reading` в обновлении не указано, поэтому оно скопировано из `dark`.')),
            option('0', t('An omitted field in an update is copied. It is not reset.', 'Поле, не указанное в обновлении, копируется, а не обнуляется.')),
            option('true', t('That is the field `lit` of the new record.', 'Это значение поля `lit` новой записи.'))),
       read(t('What is `dark.lit` after both definitions?', 'Чему равно `dark.lit` после обоих определений?'),
            t('Ask which record the update produced.', 'Спросите себя, какую запись создало обновление.'),
            t('The definition of `dark` omits `lit`. Look at the structure.', 'В определении `dark` поле `lit` пропущено. Посмотрите на объявление структуры.'),
            option('false', t('The default filled the omitted field. The update made a separate record.', 'Пропущенное поле получило значение по умолчанию. Обновление создало отдельную запись.')),
            option('true', t('Only `shining` has the light on. `dark` stays as it was defined.', 'Свет включён только у `shining`. Значение `dark` осталось таким, как в определении.')),
            option(t('It has no value.', 'Значения нет.'), t('Every `Dial` has both fields. The default supplies this one.', 'У каждого `Dial` есть оба поля. Это поле заполнено по умолчанию.')),
            key='original'),
       fill(t('Copy `shining` and switch its light off.', 'Скопируйте `shining` и выключите свет.'), '{ shining with lit := ___ }', 'false',
            t('Name the new value of the listed field.', 'Укажите новое значение перечисленного поля.'),
            t('The field has type `Bool`.', 'Поле имеет тип `Bool`.'),
            t('The copy keeps the reading seven and has its light off.', 'В копии сохранилось показание семь, а свет выключен.'), ('true', 'false')))

term('by', 'by', t('Start of a proof script', 'Начало скрипта доказательства'),
     t('After `by` comes a sequence of proof steps instead of a term. When reading a claim, you can stop before `:= by`.',
       'После `by` вместо терма идёт последовательность шагов доказательства. Чтобы прочитать утверждение, достаточно дойти до `:= by`.'),
     'theorem three : 1 + 2 = 3 := by\n  rfl', t('The claim is `1 + 2 = 3`. The rest is its proof.', 'Утверждение — `1 + 2 = 3`. Остальное — его доказательство.'))
lesson('statement-parts', t('Where does the claim end?', 'Где заканчивается утверждение?'), 'by let theorem update',
       t("Find the colon after the parameter list. The claim starts there. It may contain its own `:=`: a `let` gives a name to a value for the rest of the claim, and an update sets a field. The proof starts after the whole claim, here at the last `:=`.\n\nThe word `by` opens a proof script. Lean has checked it, so on a first reading you may cover it. The mark in `d'` is part of the name, read “d prime”.",
         "Найдите двоеточие после списка параметров: с него начинается утверждение. Внутри него могут быть свои знаки `:=`. Так, `let` даёт имя значению до конца утверждения, а обновление задаёт поле. Доказательство начинается после всего утверждения, здесь — у последнего `:=`.\n\nСлово `by` открывает скрипт доказательства. Lean его уже проверил, поэтому при первом чтении его можно закрыть рукой. Штрих в `d'` — часть имени."),
       """theorem dim (d : Dial) :
    let d' : Dial := { d with lit := false }
    d'.reading = d.reading ∧ d'.lit = false := by
  exact And.intro rfl rfl""",
       sort(t('Sort the pieces of this theorem.', 'Распределите части этой теоремы.'),
            [t('Input', 'Аргумент'), t('Claim', 'Утверждение'), t('Proof', 'Доказательство')],
            t('Mark the first colon outside the parentheses and the last `:=`.', 'Отметьте первое двоеточие вне скобок и последний знак `:=`.'),
            t('Everything between the two marks is the claim, including the line with `let`.', 'Всё между этими отметками — утверждение, включая строку с `let`.'),
            t('Put `d : Dial` with the inputs and the line starting with `exact` with the proof. The other two pieces are the claim.', 'Отнесите `d : Dial` к аргументам, а строку с `exact` — к доказательству. Две оставшиеся части составляют утверждение.'),
            item('`(d : Dial)`', 0, t('It stands before the colon. The caller chooses the dial.', 'Стоит до двоеточия. Значение выбирает тот, кто применяет теорему.')),
            item("`let d' : Dial := { d with lit := false }`", 1, t('This `:=` names a value inside the claim.', 'Здесь `:=` даёт имя значению внутри утверждения.')),
            item("`d'.reading = d.reading ∧ d'.lit = false`", 1, t('This is what the theorem says about the named copy.', 'Это сказано о копии, которой дали имя.')),
            item('`exact And.intro rfl rfl`', 2, t('It follows the last `:=` and the word `by`.', 'Стоит после последнего `:=` и слова `by`.'))),
       read(t('What does the claim say?', 'О чём говорит утверждение?'),
            t("Replace `d'` by its description.", "Замените `d'` его описанием."),
            t("The name `d'` always stands for one particular copy of `d`.", "Имя `d'` всегда обозначает одну определённую копию `d`."),
            option(t('The copy with its light off keeps the reading.', 'Копия с выключенным светом сохраняет показание.'), t('Both equalities describe the copy. The first compares its reading with that of `d`.', 'Оба равенства описывают копию. Первое сравнивает её показание с показанием `d`.')),
            option(t('Every dial with the same reading has its light off.', 'У любого прибора с тем же показанием свет выключен.'), t('The claim describes one particular copy, not every dial with this reading.', 'Утверждение описывает одну определённую копию, а не все приборы с таким показанием.')),
            option(t('After the theorem, the light of `d` is off.', 'После теоремы свет у `d` выключен.'), t('A theorem changes nothing. It states facts about `d` and its copy.', 'Теорема ничего не меняет. Она сообщает факты о `d` и его копии.'))))

lesson('binder-kinds', t('Data, property or evidence?', 'Данные, свойство или доказательство?'), 'binder predicate hypothesis prop',
       t('Classify each input by its type, not by its name. A type such as `Nat` or `Nat → Nat` asks for data. The type `Nat → Prop` asks for a property: a predicate that turns a number into a claim. If the type is itself a claim, the caller must supply evidence.\n\nChoosing a property proves nothing about it. In this theorem, only `law` carries a fact.',
         'Определяйте роль аргумента по его типу, а не по имени. Тип вроде `Nat` или `Nat → Nat` требует данных. Тип `Nat → Prop` требует свойства, то есть предиката, который превращает число в утверждение. Если тип сам является утверждением, нужно передать его доказательство.\n\nВыбор свойства ничего о нём не доказывает. В этой теореме факт содержит только `law`.'),
       '''theorem pickOne (f : Nat → Nat) (ok : Nat → Prop)
    (start : Nat) (law : ∀ n, ok (f n)) :
    ok (f start) := law start''',
       sort(t('What does each input supply?', 'Что даёт каждый аргумент?'),
            [t('Data', 'Данные'), t('Property', 'Свойство'), t('Evidence', 'Доказательство')],
            t('Look only at the type after the colon.', 'Смотрите только на тип после двоеточия.'),
            t('A function type that ends in `Prop` describes a property. A type that says something is a claim.', 'Тип функции с `Prop` в конце описывает свойство. Тип, который что-то утверждает, является высказыванием.'),
            t('`f` and `start` are data, `ok` is a property, and `law` is evidence.', '`f` и `start` — данные, `ok` — свойство, а `law` — доказательство.'),
            item('`f`', 0, t('A function from numbers to numbers is data.', 'Функция из чисел в числа — это данные.')),
            item('`ok`', 1, t('For each number it gives a claim. That claim may be false.', 'Для каждого числа она даёт утверждение. Оно может быть и ложным.')),
            item('`start`', 0, t('This is a number.', 'Это число.')),
            item('`law`', 2, t('Its type is the claim that every result of `f` satisfies `ok`.', 'Его тип — утверждение, что каждый результат `f` удовлетворяет `ok`.'))),
       choose(t('Write an input that supplies evidence that three has the property `ok`.', 'Запишите аргумент, который передаёт доказательство того, что три обладает свойством `ok`.'),
              t('The type of the input must be the claim about three.', 'Типом аргумента должно быть утверждение о тройке.'),
              t('Apply the predicate to the number.', 'Примените предикат к числу.'),
              option('(h : ok 3)', t('The type `ok 3` is a claim, and `h` is its evidence.', 'Тип `ok 3` — утверждение, а `h` — его доказательство.')),
              option('(ok3 : Nat → Prop)', t('This introduces another property. The name proves nothing.', 'Так вводится ещё одно свойство. Имя ничего не доказывает.')),
              option('(h : Prop)', t('This asks for some claim, not for evidence of a given one.', 'Здесь нужно какое-то утверждение, а не доказательство заданного.'))),
       read(t('A caller passes the predicate `fun n => n < 0` as `ok`. Which input can they no longer supply?', 'В качестве `ok` передали предикат `fun n => n < 0`. Какой аргумент теперь невозможно предоставить?'),
            t('No natural number is below zero.', 'Ни одно натуральное число не меньше нуля.'),
            t('Substitute this predicate in the type of each remaining input.', 'Подставьте этот предикат в типы остальных аргументов.'),
            option('`law`', t('It would have to prove `f n < 0`. The theorem accepts the predicate but can no longer be used.', 'Пришлось бы доказать `f n < 0`. Такой предикат допустим, но применить теорему уже нельзя.')),
            option('`start`', t('Any natural number is still a valid `start`.', 'Для `start` по-прежнему подходит любое натуральное число.')),
            option('`f`', t('Any function from numbers to numbers is still allowed.', 'По-прежнему допустима любая функция из чисел в числа.')), key='unusable'))

term('signature', '#check @f', t('Full signature', 'Полная сигнатура'),
     t('With `@`, `#check` lists every input, including implicit ones and those added by surrounding `variable` lines.',
       'С `@` команда `#check` показывает все аргументы, включая неявные и добавленные командой `variable`.'),
     '#check @id', t('The hidden type parameter appears in the output.', 'В ответе виден скрытый параметр типа.'))
lesson('signature', t('See every input', 'Видим все аргументы'), 'signature implicit section',
       t('An input may be written far from the theorem. Lean adds a `variable` from the same section if the statement mentions it. A line such as `include law` adds a variable that only the proof needs.\n\nCurly braces mean that Lean infers the argument. It is still an input, and an evidence argument in braces is still a condition. Ask Lean for the full signature with `#check @roomLeft`. It prints:\n\n`∀ {limit n : Nat}, n < limit → n + 1 ≤ limit`',
         'Аргумент может быть указан далеко от теоремы. Lean добавляет переменную из `variable` того же раздела, если она упомянута в утверждении. Если она нужна только в доказательстве, её подключает строка вида `include law`.\n\nФигурные скобки означают, что Lean сам выводит аргумент. Он всё равно остаётся аргументом, а доказательство в фигурных скобках — условием. Полную сигнатуру покажет `#check @roomLeft`:\n\n`∀ {limit n : Nat}, n < limit → n + 1 ≤ limit`'),
       '''section
variable {limit : Nat}

theorem roomLeft {n : Nat} (h : n < limit) :
    n + 1 ≤ limit := h
end

#check @roomLeft''',
       read(t('Which input is not declared in the lines of the theorem itself?', 'Какой аргумент не объявлен в строках самой теоремы?'),
            t('Compare the full signature with the header of `roomLeft`.', 'Сравните полную сигнатуру с заголовком `roomLeft`.'),
            t('Look for the `variable` line above it.', 'Найдите выше строку с `variable`.'),
            option('`limit`', t('The surrounding section declares it. The statement mentions it, so Lean adds it as an input.', 'Он объявлен в окружающем разделе. Утверждение его упоминает, поэтому Lean добавляет его к аргументам.')),
            option('`n`', t('The header declares `n` in braces.', 'Параметр `n` указан в заголовке в фигурных скобках.')),
            option('`h`', t('The header declares this evidence in round brackets.', 'Это доказательство указано в заголовке в круглых скобках.'))),
       choose(t('Ask Lean for the full signature of the earlier theorem `pickOne`.', 'Запросите полную сигнатуру предыдущей теоремы `pickOne`.'),
              t('You want its type with all inputs.', 'Нужен её тип со всеми аргументами.'),
              t('Put `@` directly before the name.', 'Поставьте `@` непосредственно перед именем.'),
              option('#check @pickOne', t('Lean shows the inputs, the evidence it needs and the conclusion.', 'Lean покажет аргументы, необходимые доказательства и заключение.')),
              option('#eval pickOne', t('This tries to compute a value. We want to read the claim.', 'Так запускают вычисление. А нам нужно прочитать утверждение.')),
              option('#print axioms pickOne', t('This reports the axioms used by the proof. It does not show the inputs.', 'Так выводятся аксиомы, на которые опирается доказательство, но не аргументы.'))),
       read(t('An unfamiliar theorem contains `{h : n < limit}`. What do the braces change?', 'В незнакомой теореме встретилось `{h : n < limit}`. Что меняют фигурные скобки?'),
            t('Recall how Lean handles implicit arguments.', 'Вспомните, как Lean обрабатывает неявные аргументы.'),
            t('Ask who writes the argument and whether it is still needed.', 'Спросите себя, кто указывает аргумент и нужен ли он.'),
            option(t('Lean has to find the evidence. The condition remains.', 'Доказательство должен найти сам Lean. Условие остаётся.'), t('If Lean cannot infer the argument, the caller has to give it by name.', 'Если Lean не сумеет вывести аргумент, его придётся передать по имени.')),
            option(t('The condition is optional.', 'Условие становится необязательным.'), t('An implicit argument is still part of the type. Without it, the theorem cannot be applied.', 'Неявный аргумент остаётся частью типа. Без него применить теорему нельзя.')),
            option(t('The theorem proves the condition.', 'Теорема доказывает это условие.'), t('It is an input. The conclusion stands after the last arrow or colon.', 'Это аргумент. Заключение стоит после последней стрелки или двоеточия.')), key='braces'))

lesson('names', t('Which marks are only names?', 'Какие знаки — просто имена?'), 'implicit forall exists wildcard',
       t("Several marks are simply part of a name. `d₀`, `d` and `d'` are three separate inputs, read “d zero”, “d” and “d prime”. Only the premises connect them.\n\nA quantifier can introduce several names at once. In `∀ {i j}, …` the claim covers every pair, although Lean finds both values when you use it. In `∃ (f : …) (g : …), …` two witnesses follow one another. A witness can be a whole function.",
         "Некоторые знаки — просто часть имени. `d₀`, `d` и `d'` — три отдельных аргумента: «d ноль», «d» и «d штрих». Связывают их только посылки.\n\nОдин квантор может вводить сразу несколько имён. В `∀ {i j}, …` речь идёт о любой паре, хотя при использовании Lean сам находит оба значения. В `∃ (f : …) (g : …), …` два свидетеля следуют друг за другом. Свидетелем может быть и целая функция."),
       """theorem sameReading {d₀ d d' : Dial}
    (first : d.reading = d₀.reading)
    (second : d'.reading = d.reading) :
    d'.reading = d₀.reading :=
  second.trans first

def «end» : Nat := 9

#check ∀ {i j}, i < j → j < «end» → i < «end»
#check ∃ (f : Nat → Nat) (g : Nat → Bool),
  ∀ n, g (f n) = true""",
       read(t('What do the inputs of `sameReading` tell you about the three dials?', 'Что аргументы `sameReading` сообщают о трёх приборах?'),
            t('Ignore the marks in the names.', 'Не обращайте внимания на знаки в именах.'),
            t('Read only the two equations `first` and `second`.', 'Прочитайте только два равенства: `first` и `second`.'),
            option(t('All three show the same reading.', 'Показания у всех трёх одинаковы.'), t('The premises say this about the readings and nothing else.', 'Посылки сообщают это о показаниях, и больше ничего.')),
            option(t('`d₀` was read first.', '`d₀` прочитан первым.'), t('The zero belongs to the name. No premise speaks about time.', 'Ноль — часть имени. О времени в посылках речи нет.')),
            option(t("`d'` is an exact copy of `d`.", "`d'` — точная копия `d`."), t('Only the readings agree. The lights may differ.', 'Совпадают только показания. Свет может быть разным.'))),
       read(t('A library proves `∀ {i j}, R i j → S j`. For which pairs does the theorem guarantee `S j`?', 'В библиотеке доказано `∀ {i j}, R i j → S j`. Для каких пар теорема гарантирует `S j`?'),
            t('The braces change how the values are supplied.', 'Фигурные скобки меняют способ передачи значений.'),
            t('Read the quantifier as if the brackets were round.', 'Прочитайте квантор так, будто скобки круглые.'),
            option(t('For all pairs with `R i j`', 'Для всех пар, где верно `R i j`'), t('Lean only works out which pair a particular use is about.', 'Lean лишь определяет, о какой паре идёт речь при каждом использовании.')),
            option(t('For one pair that Lean finds', 'Для одной пары, которую найдёт Lean'), t('That would be an `∃`. The braces do not turn “every” into “some”.', 'Это был бы `∃`. Скобки не превращают «каждый» в «некоторый».')),
            option(t('Only for two different values', 'Только для двух разных значений'), t('Different names may stand for the same value.', 'Разные имена могут обозначать одно и то же значение.')), key='pairs'),
       choose(t('Which claim promises one function and one number that work for every `n`?', 'Какое утверждение обещает одну функцию и одно число, которые годятся для любого `n`?'),
              t('Whatever comes after `∀ n` may change with `n`.', 'Всё, что стоит после `∀ n`, может меняться вместе с `n`.'),
              t('Put both witnesses before `∀ n`.', 'Поставьте обоих свидетелей перед `∀ n`.'),
              option('∃ (f : Nat → Nat) (k : Nat), ∀ n, f n < k', t('First a function is chosen, then a number. Both are fixed before `n`.', 'Сначала выбирается функция, затем число. Оба выбора сделаны до `n`.')),
              option('∃ f : Nat → Nat, ∀ n, ∃ k, f n < k', t('The function is fixed, but the number may change with `n`.', 'Функция зафиксирована, но число может меняться вместе с `n`.')),
              option('∀ n, ∃ (f : Nat → Nat) (k : Nat), f n < k', t('Here both may change with `n`.', 'Здесь вместе с `n` могут меняться оба.')), key='two-witnesses'),
       table=table([t('Spelling', 'Запись'), t('Meaning', 'Значение')],
                   ["`d'`, `d₀`, `d_`", t('Names. They state no order and no connection.', 'Имена. Ни порядка, ни связи они не выражают.')],
                   ['`«end»`', t('A name too. Without the quotes, `end` is a word of Lean itself.', 'Тоже имя. Без кавычек `end` — служебное слово Lean.')],
                   ['`_`', t('Not a name. Lean infers this argument, or a pattern ignores the value.', 'Не имя. Lean сам выводит этот аргумент, а в образце значение пропускается.')]))

term('precedence', '∧ ∨ →', t('Order of logical symbols', 'Приоритет логических знаков'),
     t('Without parentheses, `¬` binds most tightly, followed by `∧`, `∨` and `→`. Arrows group to the right.',
       'Без скобок сильнее всего связывает `¬`, затем идут `∧`, `∨` и `→`. Стрелки группируются вправо.'),
     '#check ∀ P Q R : Prop, P ∧ Q → R', t('Read this as `(P ∧ Q) → R`.', 'Читайте как `(P ∧ Q) → R`.'))
lesson('grouping', t('Put the brackets back', 'Восстанавливаем скобки'), 'precedence and or implies forall',
       t('Long claims often omit brackets. The sign `∧` holds its parts together more tightly than `∨`, and both more tightly than `→`. Arrows group to the right, so `P → Q → R` means `P → (Q → R)`.\n\nA quantifier covers everything after its comma, as far as it can. Only a closing bracket stops it. In `(∀ n, P n) ∧ Q` the claim `Q` is outside. In `∀ n, P n ∧ Q` it is inside. Indentation does not decide this.',
         'В длинных утверждениях скобки часто опускают. Знак `∧` связывает свои части сильнее, чем `∨`, а оба они — сильнее, чем `→`. Стрелки группируются вправо: `P → Q → R` означает `P → (Q → R)`.\n\nКвантор действует на всё, что стоит после запятой, — настолько далеко, насколько возможно. Остановить его может только закрывающая скобка. В `(∀ n, P n) ∧ Q` утверждение `Q` находится снаружи, а в `∀ n, P n ∧ Q` — внутри. Отступы на это не влияют.'),
       '#check (∀ P Q R S T : Prop, P ∧ Q ∨ R → S → T)',
       choose(t('Which version has all brackets restored correctly?', 'Где скобки восстановлены верно?'),
              t('Start with the sign that binds most tightly.', 'Начните со знака, который связывает сильнее всего.'),
              t('Bracket `P ∧ Q`, then the part before the first arrow. Treat the right side last.', 'Заключите в скобки `P ∧ Q`, затем всё до первой стрелки. Правую часть оставьте напоследок.'),
              option('((P ∧ Q) ∨ R) → (S → T)', t('One premise is a disjunction. The next premise is `S`.', 'Первая посылка — дизъюнкция, вторая — `S`.')),
              option('(P ∧ (Q ∨ R)) → (S → T)', t('This requires `P` in every case. The original also accepts `R` alone.', 'Здесь `P` нужно всегда. В исходном утверждении достаточно и одного `R`.')),
              option('(((P ∧ Q) ∨ R) → S) → T', t('Arrows group to the right, not to the left.', 'Стрелки группируются вправо, а не влево.'))),
       sort(t('Which sign is outermost in each claim?', 'Какой знак в каждом утверждении самый внешний?'),
            ['`∀`', '`∧`', '`→`'],
            t('Restore the brackets first.', 'Сначала восстановите скобки.'),
            t('The outermost sign is the one that joins the parts last.', 'Самый внешний знак — тот, что соединяет части в последнюю очередь.'),
            t('Only the claim that starts with a bracketed quantifier has `∧` outside. A quantifier without brackets covers the rest.', 'Знак `∧` внешний только там, где квантор закрыт скобками. Квантор без скобок действует до конца.'),
            item('`(∀ n, P n) ∧ Q`', 1, t('The bracket closes the scope of the quantifier before `∧`.', 'Скобка завершает область действия квантора до знака `∧`.')),
            item('`∀ n, P n ∧ Q`', 0, t('The quantifier covers the whole conjunction.', 'Квантор действует на всю конъюнкцию.')),
            item('`P ∧ Q → R`', 2, t('The conjunction is the premise of the arrow.', 'Конъюнкция служит посылкой импликации.')),
            item('`P → Q ∧ R`', 2, t('The arrow gives both `Q` and `R`.', 'Из посылки следуют и `Q`, и `R`.')),
            item('`∀ n, P n → Q`', 0, t('The arrow is inside the quantifier.', 'Импликация стоит внутри квантора.'))))

lesson('conditional-witness', t('A witness, but only under a condition', 'Свидетель при выполнении условия'), 'forall exists implies by',
       t('Many contracts have the shape “for every input that meets a condition, there is a result”. Read `∀ n, P n → ∃ k, Q n k` from left to right. You get `n`, then evidence of `P n`, and only then a witness `k`. It may depend on `n`.\n\nFor an `n` that violates `P`, the claim promises nothing. It does not even say that there is no witness. Below, two smaller numbers add up to `n`. The word `omega` names an automatic proof step for simple arithmetic.',
         'Многие контракты устроены так: «для каждого аргумента, удовлетворяющего условию, найдётся результат». Читайте `∀ n, P n → ∃ k, Q n k` слева направо. Сначала дано `n`, затем доказательство `P n` и только потом появляется свидетель `k`. Он может зависеть от `n`.\n\nЕсли для `n` условие `P` не выполнено, утверждение ничего не обещает. Из него даже не следует, что свидетеля нет. Ниже сумма двух меньших чисел равна `n`. Словом `omega` обозначен автоматический шаг доказательства для простой арифметики.'),
       '''theorem splitLarge : ∀ n : Nat, 2 ≤ n →
    ∃ a b : Nat, a < n ∧ b < n ∧ a + b = n :=
  fun n h => ⟨1, n - 1, by omega, by omega, by omega⟩''',
       read(t('What does the theorem promise for `n = 1`?', 'Что теорема обещает при `n = 1`?'),
            t('Try to supply the inputs in order.', 'Попробуйте по порядку передать аргументы.'),
            t('The second input must be evidence of `2 ≤ 1`.', 'Вторым аргументом должно быть доказательство `2 ≤ 1`.'),
            option(t('It promises nothing.', 'Ничего'), t('The condition fails, so the promise does not apply.', 'Условие не выполнено, поэтому обещание не действует.')),
            option(t('Two numbers whose sum is one', 'Два числа с суммой один'), t('The witnesses come after the condition `2 ≤ n`.', 'Свидетели появляются только после условия `2 ≤ n`.')),
            option(t('That no such numbers exist', 'Что таких чисел нет'), t('That happens to be true, but this theorem does not say it.', 'Это правда, но теорема об этом не говорит.'))),
       read(t('When are `a` and `b` chosen?', 'Когда выбираются `a` и `b`?'),
            t('Follow the claim from left to right.', 'Прочитайте утверждение слева направо.'),
            t('Everything to the left of `∃` is already known at that point.', 'Всё, что стоит слева от `∃`, к этому моменту уже известно.'),
            option(t('After `n` and the evidence are given', 'Когда `n` и доказательство уже даны'), t('For another `n` the numbers may be different.', 'Для другого `n` числа могут быть другими.')),
            option(t('Once, before `n` is known', 'Один раз, до того как известно `n`'), t('Then `∃` would have to stand before `∀`.', 'Тогда `∃` стоял бы перед `∀`.')),
            option(t('Together with `n`, by the caller', 'Одновременно с `n`, вызывающей стороной'), t('The theorem supplies the witnesses. The caller supplies `n` and the evidence.', 'Свидетелей предоставляет теорема, а вызывающая сторона передаёт `n` и доказательство.')), key='when'),
       choose(t('Which additional input lets you use the theorem for six?', 'Какой ещё аргумент нужен, чтобы применить теорему к шести?'),
              t('Replace `n` by six in the condition.', 'Подставьте шесть вместо `n` в условие.'),
              t('The smaller number stands on the left.', 'Меньшее число стоит слева.'),
              option('(h : 2 ≤ 6)', t('With six and this evidence you obtain the two numbers.', 'Передав шесть и это доказательство, вы получите два числа.')),
              option('(h : 6 ≤ 2)', t('This reverses the condition.', 'Здесь условие перевёрнуто.')),
              option('(h : ∃ a : Nat, a < 6)', t('This looks like part of the result. The theorem asks for the lower bound.', 'Это похоже на часть результата. А теореме нужна нижняя граница.'))))

chapter('laws', t('Laws inside records', 'Законы внутри записей'),
        t('A dependency can bring data together with evidence. Find what each input really guarantees.',
          'Вместе с данными зависимость может содержать доказательства. Выясним, что на самом деле гарантирует каждый аргумент.'), 'context')

term('product', 'A × B', t('Pair type', 'Тип пар'),
     t('A value of `A × B` contains one value of each type. Longer tuples are nested to the right.',
       'Значение типа `A × B` содержит по одному значению каждого типа. Более длинные наборы вложены вправо.'),
     '#check ((4, true) : Nat × Bool)', t('The first part is a number and the second is a Boolean.', 'Первая часть — число, вторая — логическое значение.'))
term('projection', 'p.1', t('Pair projection', 'Проекция пары'),
     t('For a pair `p`, `p.1` is its first part and `p.2` is everything after it. They also select the two sides of a proof of `P ∧ Q`.',
       'Для пары `p` запись `p.1` даёт первую часть, а `p.2` — всё остальное. Так же выбирают две части доказательства `P ∧ Q`.'),
     '#eval ((4, true, 9) : Nat × Bool × Nat).2.1', t('Skip the first part, then take the first of the rest: `true`.', 'Пропускаем первую часть и берём первую из оставшихся: `true`.'))
lesson('pairs', t('Several results at once', 'Несколько результатов сразу'), 'product projection let',
       t('A function can return several values as a tuple. The type `Nat × Bool × Nat` is a pair whose second part is another pair: `(n, (b, m))`. So `.1` is the first number, `.2.1` the Boolean and `.2.2` the last number.\n\nA `let` can take a tuple apart by position. An underscore ignores one part. The same projections apply to a proof `h : P ∧ Q`: `h.1` proves `P` and `h.2` proves `Q`.',
         'Функция может вернуть сразу несколько значений. Тип `Nat × Bool × Nat` — это пара, вторая часть которой тоже пара: `(n, (b, m))`. Поэтому `.1` — первое число, `.2.1` — логическое значение, а `.2.2` — последнее число.\n\nС помощью `let` набор можно разобрать по позициям. Подчёркивание пропускает одну часть. Те же проекции применимы к доказательству `h : P ∧ Q`: `h.1` доказывает `P`, а `h.2` доказывает `Q`.'),
       '''def visit (n : Nat) : Nat × Bool × Nat :=
  (n, n == 0, n + 1)

#eval (visit 4).1
#eval (visit 4).2.1

def nextVisit (n : Nat) : Nat :=
  let (_, _, next) := visit n
  next''',
       read(t('What is `(visit 0).2.1`?', 'Чему равно `(visit 0).2.1`?'),
            t('First write out the whole tuple for zero.', 'Сначала запишите весь набор для нуля.'),
            t('After `.2` you have the pair `(true, 1)`.', 'После `.2` остаётся пара `(true, 1)`.'),
            option('true', t('The test `0 == 0` is the first part of the remaining pair.', 'Проверка `0 == 0` — первая часть оставшейся пары.')),
            option('0', t('This is `(visit 0).1`.', 'Это `(visit 0).1`.')),
            option('1', t('This is `(visit 0).2.2`.', 'Это `(visit 0).2.2`.'))),
       choose(t('Select the last number of `visit 4`.', 'Выберите последнее число из `visit 4`.'),
              t('Skip two parts.', 'Пропустите две части.'),
              t('The second `.2` acts on the inner pair.', 'Второе `.2` применяется к внутренней паре.'),
              option('(visit 4).2.2', t('Both steps take the rest of a pair. The result is five.', 'Оба шага берут остаток пары. Получаем пять.')),
              option('(visit 4).3', t('A triple is a nested pair, so there is no third projection.', 'Тройка — это вложенная пара, поэтому третьей проекции нет.')),
              option('(visit 4).2', t('This is still a pair of a Boolean and a number.', 'Это ещё пара из логического значения и числа.'))),
       read(t('Suppose `h : 2 < n ∧ n < 9`. What does `h.2` prove?', 'Пусть `h : 2 < n ∧ n < 9`. Что доказывает `h.2`?'),
            t('A proof of `∧` contains two proofs.', 'Доказательство `∧` содержит два доказательства.'),
            t('Take the claim to the right of `∧`.', 'Возьмите утверждение справа от `∧`.'),
            option('n < 9', t('The second projection gives the right side.', 'Вторая проекция даёт правую часть.')),
            option('2 < n', t('This is what `h.1` proves.', 'Это доказывает `h.1`.')),
            option('2 < 9', t('That would combine both parts. Each projection gives only one of them.', 'Для этого понадобились бы обе части. Каждая проекция даёт только одну.')), key='proof-part'))

term('method', 'x.f a', t('Call written with a dot', 'Вызов через точку'),
     t('If `x` has type `A`, then `x.f` calls the function `A.f` and puts `x` into its argument of type `A`.',
       'Если `x` имеет тип `A`, запись `x.f` вызывает функцию `A.f` и подставляет `x` вместо её аргумента типа `A`.'),
     '#eval [2, 5].length', t('This calls `List.length` with the list.', 'Здесь `List.length` вызывается с этим списком.'))
lesson('dot-calls', t('A dot can call a function', 'Точка может вызывать функцию'), 'method field namespace',
       t('So far a dot selected a field. The same notation can call a function. If `d` is a `Dial`, then `d.twice` means `Dial.twice d`. To tell them apart, look for the name in the structure declaration. If it is not a field, there is a function in the namespace of the type.\n\nLean puts the value into the matching position, which need not be the first. The call `xs.map f` means `List.map f xs`.',
         'До сих пор точка выбирала поле. С её помощью можно и вызвать функцию. Если `d` имеет тип `Dial`, то `d.twice` означает `Dial.twice d`. Чтобы различить эти случаи, поищите имя в объявлении структуры. Если такого поля нет, значит, это функция из пространства имён типа.\n\nLean подставляет значение на подходящее место, и оно не обязательно первое. Вызов `xs.map f` означает `List.map f xs`.'),
       '''def Dial.twice (d : Dial) : Nat :=
  d.reading + d.reading

#eval dark.reading
#eval dark.twice
#eval [3, 1].map bump''',
       read(t('How does Lean understand `dark.twice`?', 'Как Lean понимает `dark.twice`?'),
            t('Check the fields of `Dial`.', 'Проверьте поля `Dial`.'),
            t('There is no field `twice`. Look for a definition with the longer name.', 'Поля `twice` нет. Найдите определение с полным именем.'),
            option(t('It calls `Dial.twice` with `dark`.', 'Вызывает `Dial.twice` с аргументом `dark`.'), t('The result is `7 + 7`, that is, fourteen.', 'Получаем `7 + 7`, то есть четырнадцать.')),
            option(t('It reads a stored field.', 'Читает сохранённое поле.'), t('`Dial` stores only `reading` and `lit`.', 'В `Dial` хранятся только `reading` и `lit`.')),
            option(t('It replaces the reading in `dark` by twice its value.', 'Заменяет показание в `dark` удвоенным.'), t('The call returns a number. `dark` itself does not change.', 'Вызов возвращает число. Сам `dark` не меняется.'))),
       choose(t('Write `[3, 1].map bump` without the dot call.', 'Запишите `[3, 1].map bump` без вызова через точку.'),
              t('Put the type before the function name.', 'Поставьте имя типа перед именем функции.'),
              t('For `List.map` the function comes before the list.', 'У `List.map` функция стоит перед списком.'),
              option('List.map bump [3, 1]', t('The list goes to the second position. The result is `[4, 2]`.', 'Список попадает на второе место. Получается `[4, 2]`.')),
              option('List.map [3, 1] bump', t('The order of the arguments is reversed.', 'Аргументы стоят в обратном порядке.')),
              option('bump [3, 1]', t('`bump` expects one number, not a list.', '`bump` ожидает одно число, а не список.'))))

lesson('nested-update', t('An update inside an update', 'Обновление внутри обновления'), 'update field',
       t('A record can contain another record. To change a field of the inner one, build a new inner record and store it in a copy of the outer one. Read from the inside: `{ p.dial with lit := true }` is a dial, and `p with dial := …` puts it into the panel.\n\nThere is also a short form. If a variable has the same name as the field, `{ d with lit }` means `{ d with lit := lit }`.',
         'Запись может содержать другую запись. Чтобы изменить поле внутренней, создают новую внутреннюю запись и помещают её в копию внешней. Читайте изнутри: `{ p.dial with lit := true }` — это прибор, а `p with dial := …` помещает его на панель.\n\nЕсть и краткая форма. Если имя переменной совпадает с именем поля, `{ d with lit }` означает `{ d with lit := lit }`.'),
       '''structure Panel where
  name : String
  dial : Dial

def switchOn (p : Panel) : Panel :=
  { p with dial := { p.dial with lit := true } }

def setLight (d : Dial) (lit : Bool) : Dial :=
  { d with lit }''',
       sort(t('Compare `switchOn p` with `p`. What stays the same for every panel?', 'Сравните `switchOn p` с `p`. Что одинаково для любой панели?'),
            [t('Always the same', 'Всегда одинаково'), t('May differ', 'Может отличаться')],
            t('Read the inner update first.', 'Сначала прочитайте внутреннее обновление.'),
            t('Every field that is not listed is copied, on both levels.', 'Все неперечисленные поля копируются на обоих уровнях.'),
            t('Only the light is listed. The whole `dial` differs whenever its light differs.', 'Перечислен только свет. Если отличается свет, отличается и весь `dial`.'),
            item('`p.name`', 0, t('The outer update lists only `dial`.', 'Во внешнем обновлении указано только `dial`.')),
            item('`p.dial.reading`', 0, t('The inner update copies the reading.', 'Внутреннее обновление копирует показание.')),
            item('`p.dial.lit`', 1, t('It becomes `true`. It was possibly `false` before.', 'Станет `true`, а раньше могло быть `false`.')),
            item('`p.dial`', 1, t('A record with another field value is another record.', 'Запись с другим значением поля — уже другая запись.'))),
       choose(t('Write the short form `{ d with lit }` in full.', 'Запишите краткую форму `{ d with lit }` полностью.'),
              t('The variable and the field have the same name.', 'Переменная и поле называются одинаково.'),
              t('The field stands left of `:=` and the variable right of it.', 'Слева от `:=` стоит поле, справа — переменная.'),
              option('{ d with lit := lit }', t('The field receives the value of the argument `lit`.', 'Поле получает значение аргумента `lit`.')),
              option('{ d with lit := true }', t('The caller chooses the value. It may be `false`.', 'Значение выбирает вызывающая сторона. Оно может быть и `false`.')),
              option('{ d with lit := d.lit }', t('This copies the old value and ignores the argument.', 'Так копируется прежнее значение, а аргумент не используется.'))))

term('membership', 'x ∈ xs', t('Membership', 'Принадлежность'),
     t('The claim that the value `x` occurs in the collection `xs`. Its negation is written `x ∉ xs`.',
       'Утверждение, что значение `x` встречается в наборе `xs`. Отрицание записывается `x ∉ xs`.'),
     '#check 4 ∈ [2, 4, 4]', t('Four occurs in the list. Repetitions do not matter.', 'Четвёрка есть в списке. Повторения не важны.'))
lesson('law-field', t('A record that brings a law', 'Запись, которая содержит закон'), 'membership structure predicate forall',
       t('Below, a catalogue has a list of numbers and a property `allows`. The third field is different: its type is a claim. Whoever builds a catalogue must prove it. Whoever receives one can use it.\n\nRead `n ∈ entries` as “`n` occurs in the list”. The law says that every allowed number is in the list. It goes in one direction only.',
         'У каталога ниже есть список чисел и свойство `allows`. Третье поле устроено иначе: его тип — утверждение. Тот, кто создаёт каталог, должен его доказать, а тот, кто получает готовый каталог, может на него опираться.\n\nЗапись `n ∈ entries` читается «`n` встречается в списке». Закон гласит, что каждое разрешённое число есть в списке. Он действует только в одну сторону.'),
       '''structure Catalogue where
  entries : List Nat
  allows : Nat → Prop
  sound : ∀ n, allows n → n ∈ entries

theorem listed (c : Catalogue) (n : Nat)
    (h : c.allows n) : n ∈ c.entries :=
  c.sound n h''',
       sort(t('What does each field supply?', 'Что даёт каждое поле?'),
            [t('Data', 'Данные'), t('Property', 'Свойство'), t('Evidence', 'Доказательство')],
            t('Classify the fields by type, just like theorem inputs.', 'Классифицируйте поля по типам, как аргументы теоремы.'),
            t('Exactly one field has a complete claim as its type.', 'Тип ровно одного поля — законченное утверждение.'),
            t('`entries` is data, `allows` is a property, and `sound` is evidence.', '`entries` — данные, `allows` — свойство, `sound` — доказательство.'),
            item('`entries`', 0, t('A concrete list of numbers.', 'Конкретный список чисел.')),
            item('`allows`', 1, t('It says which numbers are allowed but proves nothing about them.', 'Определяет, какие числа разрешены, но ничего о них не доказывает.')),
            item('`sound`', 2, t('This field holds a proof of the law.', 'В этом поле хранится доказательство закона.'))),
       read(t('You know `7 ∈ c.entries`. What does the law say about seven?', 'Известно, что `7 ∈ c.entries`. Что закон говорит о семёрке?'),
            t('Compare your fact with the premise of the law.', 'Сравните этот факт с посылкой закона.'),
            t('The law starts from `allows n` and ends at `n ∈ entries`.', 'Закон ведёт от `allows n` к `n ∈ entries`.'),
            option(t('Nothing new', 'Ничего нового'), t('Your fact is the conclusion of the law. The converse is not given.', 'Известный факт — заключение закона. Обратное утверждение не дано.')),
            option(t('Seven is allowed.', 'Семёрка разрешена.'), t('That would need a law in the other direction.', 'Для этого понадобился бы закон в обратную сторону.')),
            option(t('Seven is not allowed.', 'Семёрка запрещена.'), t('The law does not say so. We cannot tell.', 'Закон этого не утверждает. Определить нельзя.'))),
       fill(t('Complete the evidence for `4 ∈ c.entries`, given `h : c.allows 4`.', 'Завершите доказательство `4 ∈ c.entries`, если дано `h : c.allows 4`.'), 'c.___ 4 h', 'sound',
            t('Use the field that holds the law.', 'Используйте поле, в котором хранится закон.'),
            t('This field takes a number and evidence that it is allowed.', 'Оно принимает число и доказательство того, что число разрешено.'),
            t('The law, applied to four and `h`, gives exactly this claim.', 'Закон, применённый к четвёрке и `h`, даёт именно это утверждение.'), ('entries', 'allows', 'sound')))

term('nodup', 'xs.Nodup', t('No repeated entries', 'Без повторов'),
     t('The claim that no value occurs in `xs` more than once.', 'Утверждение, что ни одно значение не встречается в `xs` больше одного раза.'),
     'example : [3, 5].Nodup := by decide', t('For `[3, 3]` the claim would be false.', 'Для `[3, 3]` это утверждение было бы ложным.'))
term('prop-structure', 'structure … : Prop', t('Record of conditions', 'Запись из условий'),
     t('A structure in `Prop` is a claim. Its fields are the conditions that must all hold.',
       'Структура в `Prop` — это утверждение. Её поля — условия, которые должны выполняться все сразу.'),
     'structure Between (n : Nat) : Prop where\n  low : 2 ≤ n\n  high : n ≤ 5',
     t('Evidence of `Between 4` contains two proofs.', 'Доказательство `Between 4` содержит два доказательства.'))
lesson('law-record', t('A record made only of conditions', 'Запись, состоящая из условий'), 'prop-structure nodup membership iff',
       t('After the colon stands `Prop`, so `Complete c` is not data but a claim about one particular catalogue. It holds when all its fields can be proved. `Nodup` says that a list has no repeated entries.\n\nTogether, the two inputs of `allowedIff` give more than either alone. The catalogue brings one direction of the equivalence, and the evidence `h` brings the other.\n\nIf `Complete c` stands in a conclusion instead, the theorem has to deliver both conditions.',
         'После двоеточия стоит `Prop`, поэтому `Complete c` — это не данные, а утверждение об одном конкретном каталоге. Оно верно, если доказаны все его поля. `Nodup` означает, что в списке нет повторов.\n\nВместе два аргумента `allowedIff` дают больше, чем каждый по отдельности. Из самого каталога следует импликация в одну сторону, а из доказательства `h` — в другую.\n\nЕсли же `Complete c` стоит в заключении, теорема обязана доказать оба условия.'),
       '''structure Complete (c : Catalogue) : Prop where
  covers : ∀ n, n ∈ c.entries → c.allows n
  unique : c.entries.Nodup

theorem allowedIff (c : Catalogue) (h : Complete c)
    (n : Nat) : c.allows n ↔ n ∈ c.entries :=
  ⟨c.sound n, h.covers n⟩''',
       sort(t('Which facts come with every catalogue, and which need `Complete c`?', 'Какие факты верны для любого каталога, а каким нужно `Complete c`?'),
            [t('Every catalogue', 'Любой каталог'), t('Needs `Complete c`', 'Нужно `Complete c`')],
            t('Compare each fact with the fields of the two structures.', 'Сравните каждый факт с полями обеих структур.'),
            t('`sound` leads from `allows` to the list. `covers` leads back.', '`sound` ведёт от `allows` к списку, а `covers` — обратно.'),
            t('Only the implication from `allows` to membership comes with every catalogue.', 'Любой каталог гарантирует только импликацию от `allows` к принадлежности списку.'),
            item('`c.allows 4 → 4 ∈ c.entries`', 0, t('This is the field `sound` for four.', 'Это поле `sound` для четвёрки.')),
            item('`4 ∈ c.entries → c.allows 4`', 1, t('This is the field `covers`.', 'Это поле `covers`.')),
            item('`c.entries.Nodup`', 1, t('This is the field `unique`.', 'Это поле `unique`.')),
            item('`c.allows 4 ↔ 4 ∈ c.entries`', 1, t('One direction comes from the catalogue, but the other needs `covers`.', 'Одно направление даёт каталог, но для другого нужно `covers`.'))),
       read(t('A catalogue has the entries `[8, 8]` and allows no number. Is that possible?', 'В каталоге записи `[8, 8]`, и ни одно число не разрешено. Возможно ли это?'),
            t('Check the law `sound` first, then the conditions of `Complete`.', 'Сначала проверьте закон `sound`, затем условия `Complete`.'),
            t('If nothing is allowed, the premise of `sound` never holds.', 'Если ничего не разрешено, посылка `sound` никогда не выполняется.'),
            option(t('Yes, but it is not `Complete`.', 'Да, но он не `Complete`.'), t('The law holds because it is never triggered. Both conditions of `Complete` fail.', 'Закон выполнен, потому что его посылка никогда не верна. Оба условия `Complete` нарушены.')),
            option(t('No, eight must be allowed.', 'Нет, восьмёрка должна быть разрешена.'), t('No field of `Catalogue` requires this. It is what `covers` would add.', 'Ни одно поле `Catalogue` этого не требует. Это добавило бы `covers`.')),
            option(t('No, repeated entries are forbidden.', 'Нет, повторы запрещены.'), t('Only `Complete` forbids them.', 'Их запрещает только `Complete`.')), key='empty-law'))

term('where-def', 'where', t('Fields given after where', 'Поля после where'),
     t('A definition of a record can list its fields as `name := value` on separate lines after `where`.',
       'Определение записи может перечислять поля в виде `name := value` отдельными строками после `where`.'),
     'def origin : Nat × Nat where\n  fst := 0\n  snd := 0', t('This is the pair `(0, 0)`.', 'Это пара `(0, 0)`.'))
term('print', '#print', t('Show a declaration', 'Показать объявление'),
     t('Show how a name is declared: the body of a definition, the fields of a structure or the constructors of an inductive type.',
       'Показывает объявление имени: тело определения, поля структуры или конструкторы индуктивного типа.'),
     '#print Prod', t('The answer lists the fields `fst` and `snd`.', 'В ответе перечислены поля `fst` и `snd`.'))
lesson('build-record', t('Someone must prove the law', 'Кто-то должен доказать закон'), 'where-def print structure by',
       t('Here is one way to build a catalogue. After `where`, each line fills a field. The line `allows n := n < 3` is short for `allows := fun n => n < 3`. The field `sound` needs a proof, and Lean rejects the definition without it. A theorem about a record of conditions can use `where` too: `firstThreeComplete` proves both fields of `Complete`.\n\nTo look at the declaration behind a name, use `#print Catalogue`. For one field, use `#check @Catalogue.sound`. Outside the structure, the catalogue itself appears as the first input.',
         'Вот один из способов построить каталог. После `where` каждая строка задаёт поле. Строка `allows n := n < 3` — сокращение для `allows := fun n => n < 3`. Поле `sound` требует доказательства: без него Lean не примет определение. С `where` можно записать и теорему о записи из условий: `firstThreeComplete` доказывает оба поля `Complete`.\n\nПосмотреть, как объявлено имя, можно командой `#print Catalogue`, а отдельное поле — командой `#check @Catalogue.sound`. Вне структуры первым аргументом поля становится сам каталог.'),
       '''def firstThree : Catalogue where
  entries := [0, 1, 2]
  allows n := n < 3
  sound := by
    intro n h
    simp
    omega

theorem firstThreeComplete : Complete firstThree where
  covers := by simp [firstThree]
  unique := by simp [firstThree]

#print Catalogue''',
       choose(t('Write the line `allows n := n < 3` without the shorthand.', 'Запишите строку `allows n := n < 3` без сокращения.'),
              t('The field holds a function.', 'В поле хранится функция.'),
              t('Move `n` to the right of `:=` with `fun`.', 'Перенесите `n` вправо от `:=` с помощью `fun`.'),
              option('allows := fun n => n < 3', t('For each number, the property says that it is less than three.', 'Для каждого числа свойство утверждает, что оно меньше трёх.')),
              option('allows := n < 3', t('Here `n` is not introduced anywhere.', 'Здесь `n` нигде не введено.')),
              option('allows := 3', t('The field needs a predicate, not a number.', 'Полю нужен предикат, а не число.'))),
       read(t('Someone changes `n < 3` to `n < 4` and nothing else. What happens?', 'Кто-то заменил `n < 3` на `n < 4` и больше ничего не изменил. Что произойдёт?'),
            t('Check the law for the new allowed number.', 'Проверьте закон для нового разрешённого числа.'),
            t('Now three is allowed. Is it in the list?', 'Теперь разрешена тройка. Есть ли она в списке?'),
            option(t('Lean rejects the definition.', 'Lean отклонит определение.'), t('The law fails for three, so the proof no longer goes through.', 'Для тройки закон нарушен, поэтому доказательство больше не проходит.')),
            option(t('Lean adds three to the list.', 'Lean добавит тройку в список.'), t('Lean checks the law. It does not repair the data.', 'Lean проверяет закон, но не исправляет данные.')),
            option(t('The definition stays valid but its law is false.', 'Определение останется верным, но закон будет ложным.'), t('A value of `Catalogue` always comes with a proof of its law.', 'Значение `Catalogue` всегда содержит доказательство своего закона.'))),
       choose(t('Which command shows the conditions inside `Complete`?', 'Какая команда покажет условия внутри `Complete`?'),
              t('You want the declaration, not only the type.', 'Нужно объявление, а не только тип.'),
              t('Use the command introduced in this lesson.', 'Используйте команду из этого урока.'),
              option('#print Complete', t('Lean lists the fields `covers` and `unique` with their claims.', 'Lean перечислит поля `covers` и `unique` с их утверждениями.')),
              option('#eval Complete', t('There is nothing to compute here.', 'Вычислять здесь нечего.')),
              option('#check Complete', t('This shows `Catalogue → Prop`, but not the fields.', 'Так видно `Catalogue → Prop`, но не поля.')), key='look-inside'))

term('subtype', '{ x : A // P x }', t('Subtype', 'Подтип'),
     t('Values of type `A`, each with a proof that it satisfies `P`. For such a value `s`, `s.val` is the data and `s.property` the proof.',
       'Значения типа `A`, каждое с доказательством, что для него верно `P`. Для такого значения `s` данные — это `s.val`, а доказательство — `s.property`.'),
     '#check ((⟨4, by decide⟩ : { n : Nat // n < 5 }))', t('The value four carries a proof of `4 < 5`.', 'Вместе с четвёркой хранится доказательство `4 < 5`.'))
term('abbrev', 'abbrev', t('Abbreviation', 'Сокращение'),
     t('Gives a short name to an existing expression or type. Lean replaces the name by its meaning whenever that helps.',
       'Даёт короткое имя выражению или типу. При необходимости Lean сам раскрывает такое имя.'),
     'abbrev Age := Nat', t('An `Age` can be used wherever a `Nat` is expected.', '`Age` можно использовать везде, где ожидается `Nat`.'))
lesson('hidden-restriction', t('Conditions hidden in a type', 'Условия, скрытые в типе'), 'subtype abbrev dependent field',
       t('A theorem with the single input `b : Booking` seems to have no conditions. But look inside the type. The seat belongs to a subtype: a number with a proof that it is less than five. The field `allowed` is another law, and `book` contains the law `sound`.\n\nSo unfold the type of every input, then the types of its fields, until you reach plain data. Read `//` in a subtype as “such that”.',
         'На первый взгляд у теоремы с единственным аргументом `b : Booking` нет никаких условий. Но загляните внутрь типа. Место относится к подтипу: это число вместе с доказательством, что оно меньше пяти. Поле `allowed` — ещё один закон, а внутри `book` есть закон `sound`.\n\nПоэтому раскрывайте тип каждого аргумента, затем типы его полей, пока не дойдёте до обычных данных. Знак `//` в подтипе читается «такое, что».'),
       '''abbrev SeatNo := { n : Nat // n < 5 }

structure Booking where
  seat : SeatNo
  book : Catalogue
  allowed : book.allows seat.val

theorem seatBound (b : Booking) : b.seat.val < 5 :=
  b.seat.property''',
       read(t('Who had to prove that the seat number is less than five?', 'Кто должен был доказать, что номер места меньше пяти?'),
            t('Follow `b.seat.property` back to the type.', 'Проследите, откуда берётся `b.seat.property`.'),
            t('Without this proof no value of `SeatNo` can be built.', 'Без этого доказательства нельзя построить значение `SeatNo`.'),
            option(t('Whoever created the seat number', 'Тот, кто создал номер места'), t('The proof is stored inside the value. The theorem only takes it out.', 'Доказательство хранится внутри значения. Теорема лишь извлекает его.')),
            option(t('The theorem `seatBound`', 'Теорема `seatBound`'), t('It reuses a stored proof.', 'Она использует уже готовое доказательство.')),
            option(t('Nobody, it is an axiom', 'Никто, это аксиома'), t('The file contains no axiom. The proof is a part of the value.', 'Аксиом в коде нет. Доказательство — часть значения.'))),
       sort(t('Which facts follow from `b : Booking` alone?', 'Какие факты следуют из одного только `b : Booking`?'),
            [t('Follows', 'Следует'), t('Not guaranteed', 'Не гарантируется')],
            t('Collect the laws in `seat`, `allowed` and `book`.', 'Соберите законы из `seat`, `allowed` и `book`.'),
            t('Combine `allowed` with the law `sound` of the catalogue.', 'Соедините `allowed` с законом `sound` каталога.'),
            t('The bound and the membership follow. Nothing says that the catalogue is `Complete`.', 'Граница и принадлежность списку следуют. О том, что каталог `Complete`, ничего не сказано.'),
            item('`b.seat.val < 5`', 0, t('The type of the seat contains it.', 'Это содержится в типе места.')),
            item('`b.seat.val ∈ b.book.entries`', 0, t('`allowed` triggers the law `sound`.', '`allowed` даёт посылку для закона `sound`.')),
            item('`b.book.entries.Nodup`', 1, t('Only `Complete` would require it.', 'Этого требует только `Complete`.')),
            item('`Complete b.book`', 1, t('No field supplies this evidence.', 'Ни одно поле не даёт такого доказательства.'))),
       fill(t('Complete the evidence for `b.seat.val ∈ b.book.entries`.', 'Завершите доказательство `b.seat.val ∈ b.book.entries`.'), 'b.book.sound b.seat.val b.___', 'allowed',
            t('The law needs evidence that this number is allowed.', 'Закону нужно доказательство того, что число разрешено.'),
            t('One field of the booking has exactly the type `book.allows seat.val`.', 'У одного из полей бронирования в точности тип `book.allows seat.val`.'),
            t('The two laws from different records fit together.', 'Два закона из разных записей соединились.'), ('seat', 'book', 'allowed')))

chapter('collections', t('What is promised about lists', 'Что обещают о списках'),
        t('Distinguish membership, position, order and repetition. Always test the empty list.',
          'Различаем принадлежность, позицию, порядок и повторы. И каждый раз проверяем пустой список.'), 'data')

term('bounded', '∀ x ∈ xs', t('Quantifier over members', 'Квантор по элементам'),
     t('`∀ x ∈ xs, P x` abbreviates `∀ x, x ∈ xs → P x`. `∃ x ∈ xs, P x` abbreviates `∃ x, x ∈ xs ∧ P x`.',
       '`∀ x ∈ xs, P x` — сокращение для `∀ x, x ∈ xs → P x`, а `∃ x ∈ xs, P x` — для `∃ x, x ∈ xs ∧ P x`.'),
     '#check ∃ x ∈ [2, 9], 5 < x', t('Nine is a witness.', 'Подходит девятка.'))
lesson('bounded', t('Everyone in the list, someone in the list', 'Каждый в списке и кто-то в списке'), 'bounded membership forall exists',
       t('A quantifier can be limited to the members of a list or to numbers below a bound. The table shows what the short forms abbreviate. Note the difference: “every” hides an arrow, “some” hides an “and”.\n\nOn an empty list, `AllSmall []` is true, since there is no member to check. `SomeSmall []` is false, since there is no witness.',
         'Квантор можно ограничить элементами списка или числами меньше границы. В таблице показано, что означают краткие формы. Обратите внимание на различие: за словом «каждый» скрывается стрелка, а за словом «некоторый» — знак «и».\n\nДля пустого списка `AllSmall []` верно, потому что проверять некого. А `SomeSmall []` ложно, потому что нет свидетеля.'),
       '''def AllSmall (xs : List Nat) : Prop :=
  ∀ x ∈ xs, x < 10

def SomeSmall (xs : List Nat) : Prop :=
  ∃ x ∈ xs, x < 10''',
       choose(t('Write `∃ x ∈ xs, x < 10` in full.', 'Запишите `∃ x ∈ xs, x < 10` полностью.'),
              t('A witness must be in the list and be small.', 'Свидетель должен быть в списке и быть меньше десяти.'),
              t('Both requirements must hold, so connect them with `∧`.', 'Должны выполняться оба требования, поэтому соедините их знаком `∧`.'),
              option('∃ x, x ∈ xs ∧ x < 10', t('The witness satisfies both parts.', 'Свидетель удовлетворяет обеим частям.')),
              option('∃ x, x ∈ xs → x < 10', t('A number outside the list would satisfy this arrow. That says nothing about the list.', 'Такую стрелку выполнит любое число не из списка. О самом списке это ничего не говорит.')),
              option('∀ x, x ∈ xs → x < 10', t('This is the claim about every member.', 'Это утверждение обо всех элементах.'))),
       sort(t('Which claims are true?', 'Какие утверждения верны?'),
            [t('True', 'Верно'), t('False', 'Неверно')],
            t('Look for a counterexample or a witness.', 'Ищите контрпример или свидетеля.'),
            t('For the empty list there is neither.', 'В пустом списке нет ни того, ни другого.'),
            t('Twelve refutes the first claim. Four proves the second. On the empty list only the claim about every member holds.', 'Двенадцать опровергает первое утверждение, четыре доказывает второе. Для пустого списка верно только утверждение обо всех элементах.'),
            item('`AllSmall [4, 12]`', 1, t('Twelve is not less than ten.', 'Двенадцать не меньше десяти.')),
            item('`SomeSmall [4, 12]`', 0, t('Four is a witness.', 'Свидетель — четвёрка.')),
            item('`AllSmall []`', 0, t('There is no member that could violate it.', 'Нет элемента, который мог бы нарушить условие.')),
            item('`SomeSmall []`', 1, t('There is no member to choose as a witness.', 'Свидетеля выбрать не из чего.'))),
       table=table([t('Short form', 'Краткая запись'), t('Written in full', 'Полная запись')],
                   ['`∀ x ∈ xs, P x`', '`∀ x, x ∈ xs → P x`'],
                   ['`∃ x ∈ xs, P x`', '`∃ x, x ∈ xs ∧ P x`'],
                   ['`∀ i < n, P i`', '`∀ i, i < n → P i`'],
                   ['`∃ i < n, P i`', '`∃ i, i < n ∧ P i`']))

lesson('nobody', t('Nobody, or just not everybody?', 'Никто или просто не все?'), 'bounded not membership',
       t('Two negations look similar but say different things. `¬ ∃ x ∈ xs, P x` says that no member has the property. `¬ ∀ x ∈ xs, P x` says that at least one member lacks it.\n\nThe first holds for an empty list, the second does not. So “no bad entries” does not tell you that there are any entries. The short form `x ∉ xs` means `¬ (x ∈ xs)`.',
         'Два отрицания похожи, но говорят о разном. `¬ ∃ x ∈ xs, P x` означает, что свойством не обладает ни один элемент. `¬ ∀ x ∈ xs, P x` означает, что его нет хотя бы у одного элемента.\n\nПервое верно для пустого списка, второе — нет. Поэтому из «плохих записей нет» не следует, что записи вообще есть. Краткая форма `x ∉ xs` означает `¬ (x ∈ xs)`.'),
       '''def NoneBig (xs : List Nat) : Prop :=
  ¬ ∃ x ∈ xs, 10 ≤ x

def NotAllSmall (xs : List Nat) : Prop :=
  ¬ ∀ x ∈ xs, x < 10''',
       sort(t('Which claims are true?', 'Какие утверждения верны?'),
            [t('True', 'Верно'), t('False', 'Неверно')],
            t('Say each negation in words first.', 'Сначала сформулируйте каждое отрицание словами.'),
            t('`NoneBig` means “no member is ten or more”. `NotAllSmall` means “some member is ten or more”.', '`NoneBig` означает «нет элементов от десяти и больше», а `NotAllSmall` — «есть элемент от десяти и больше».'),
            t('In `[4, 12]` there is a big number. In the empty list there is none.', 'В `[4, 12]` большое число есть, а в пустом списке его нет.'),
            item('`NoneBig [4, 12]`', 1, t('Twelve is a big member.', 'Двенадцать — большое число.')),
            item('`NotAllSmall [4, 12]`', 0, t('Twelve is a counterexample to “all small”.', 'Двенадцать опровергает «все маленькие».')),
            item('`NoneBig []`', 0, t('An empty list has no members at all.', 'В пустом списке вообще нет элементов.')),
            item('`NotAllSmall []`', 1, t('`AllSmall []` is true, so its negation is false.', '`AllSmall []` верно, поэтому его отрицание ложно.'))),
       read(t('A report proves `¬ ∃ e ∈ log, e.failed`. What does it leave open?', 'В отчёте доказано `¬ ∃ e ∈ log, e.failed`. Что остаётся неизвестным?'),
            t('Test the claim on an empty log.', 'Проверьте утверждение на пустом журнале.'),
            t('Nothing was found, but was there anything to search?', 'Ничего не найдено. А было ли где искать?'),
            option(t('Whether the log has any entries', 'Есть ли в журнале записи'), t('An empty log satisfies the claim too.', 'Пустой журнал тоже удовлетворяет этому утверждению.')),
            option(t('Whether some recorded entry failed', 'Есть ли в журнале неудачная запись'), t('The claim excludes exactly this.', 'Именно это утверждение исключает.')),
            option(t('Whether every recorded entry avoided failure', 'Обошлись ли все записи без сбоя'), t('This is the same claim in other words. It holds however many entries there are.', 'Это то же утверждение другими словами. Оно верно, сколько бы записей ни было.')), key='open-case'),
       choose(t('Write `12 ∉ [4, 7]` with the sign `¬`.', 'Запишите `12 ∉ [4, 7]` со знаком `¬`.'),
              t('Start with the positive claim.', 'Начните с утверждения без отрицания.'),
              t('Put the whole membership claim into brackets and negate it.', 'Возьмите всё утверждение о принадлежности в скобки и поставьте отрицание.'),
              option('¬ (12 ∈ [4, 7])', t('The negation covers the whole claim.', 'Отрицание относится ко всему утверждению.')),
              option('(¬ 12) ∈ [4, 7]', t('A number cannot be negated with `¬`.', 'К числу нельзя применить `¬`.')),
              option('12 ∈ ¬ [4, 7]', t('Nor can a list.', 'К списку — тоже.'))))

lesson('option-member', t('Membership in an optional value', 'Принадлежность необязательному значению'), 'bounded option membership',
       t('Check what stands to the right of `∈`. The call `xs.head?` returns an `Option`: the first element or `none`. For an option, `x ∈ o` means `o = some x`. So `∀ x ∈ xs.head?, …` speaks about at most one value.\n\nA question mark in a name such as `head?` is part of the name. By convention it tells you that the result is optional.',
         'Смотрите, что стоит справа от `∈`. Вызов `xs.head?` возвращает `Option`: первый элемент или `none`. Для такого значения `x ∈ o` означает `o = some x`. Поэтому `∀ x ∈ xs.head?, …` говорит не более чем об одном значении.\n\nВопросительный знак в имени вроде `head?` — часть имени. По соглашению он подсказывает, что результат может отсутствовать.'),
       '''def FirstSmall (xs : List Nat) : Prop :=
  ∀ x ∈ xs.head?, x < 10

#eval [4, 12].head?
#eval ([] : List Nat).head?''',
       sort(t('Which claims are true?', 'Какие утверждения верны?'),
            [t('True', 'Верно'), t('False', 'Неверно')],
            t('Compute `head?` first.', 'Сначала вычислите `head?`.'),
            t('Only the first element is checked, if there is one.', 'Проверяется только первый элемент, если он есть.'),
            t('Only `[12, 4]` starts with a big number. An empty list has no first element to check.', 'Только `[12, 4]` начинается с большого числа. В пустом списке нет первого элемента для проверки.'),
            item('`FirstSmall [4, 12]`', 0, t('The first element is four. The rest is not checked.', 'Первый элемент — четыре. Остальные не проверяются.')),
            item('`FirstSmall [12, 4]`', 1, t('The first element is twelve.', 'Первый элемент — двенадцать.')),
            item('`FirstSmall []`', 0, t('The option is `none`, so nothing is checked.', 'Получаем `none`, поэтому проверять нечего.'))),
       choose(t('Which claim guarantees that a first element exists and is small?', 'Какое утверждение гарантирует, что первый элемент есть и он меньше десяти?'),
              t('A guarantee of existence needs a witness.', 'Чтобы гарантировать существование, нужен свидетель.'),
              t('Keep `head?`, but change the quantifier.', 'Оставьте `head?`, но замените квантор.'),
              option('∃ x ∈ xs.head?, x < 10', t('On an empty list this is false.', 'Для пустого списка это ложно.')),
              option('∀ x ∈ xs.head?, x < 10', t('An empty list satisfies this claim.', 'Пустой список удовлетворяет этому утверждению.')),
              option('∃ x ∈ xs, x < 10', t('This allows a small number at any position.', 'Здесь маленькое число может стоять на любом месте.'))))

term('index', 'xs[i]?', t('Element by position', 'Элемент по номеру'),
     t("Positions count from zero. `xs[i]?` gives an option. `xs[i]` gives the element itself and needs a proof that `i` is in range. In `xs[i]\'h` that proof is given explicitly.",
       "Позиции считаются с нуля. `xs[i]?` даёт необязательное значение. `xs[i]` даёт сам элемент, и для него нужно доказательство, что `i` не выходит за границу. В записи `xs[i]\'h` оно указано явно."),
     '#eval [5, 8][1]?', t('The second element is found: `some 8`.', 'Второй элемент найден: `some 8`.'))
lesson('indexing', t('An element at a position', 'Элемент на заданной позиции'), 'index option exists',
       t("Positions start at zero. `xs[i]?` returns `some` element or `none`, so it accepts any `i`. The form `xs[i]` returns the element itself. For that Lean needs a proof of `i < xs.length`. It often finds one on its own. In `xs[i]'h` the proof is given explicitly.\n\nIn `Located`, the second `∃` does not look for another element. Its witness `h` is the proof that position `i` exists.",
         "Позиции считаются с нуля. `xs[i]?` возвращает `some` с элементом или `none`, поэтому подходит любое `i`. Запись `xs[i]` возвращает сам элемент. Для этого Lean требуется доказательство `i < xs.length`. Часто он находит его сам, а в `xs[i]'h` доказательство передано явно.\n\nВторой знак `∃` в `Located` не ищет ещё один элемент. Его свидетель `h` — доказательство того, что позиция `i` существует."),
       '''def Located (xs : List Nat) (v : Nat) : Prop :=
  ∃ i, ∃ h : i < xs.length, xs[i]'h = v

#eval [6, 9][1]?
#eval [6, 9][2]?''',
       read(t('What does the last line print?', 'Что выведет последняя строка?'),
            t('List the positions of `[6, 9]`.', 'Перечислите позиции в `[6, 9]`.'),
            t('There are only positions zero and one.', 'Есть только позиции ноль и один.'),
            option('none', t('Position two is just past the end.', 'Позиция два находится сразу за концом списка.')),
            option('some 9', t('Nine stands at position one.', 'Девятка стоит на позиции один.')),
            option('some 0', t('A missing element is reported as `none`, not as zero.', 'Об отсутствии элемента сообщает `none`, а не ноль.'))),
       read(t("What is `h` in `xs[i]'h`?", "Что такое `h` в `xs[i]'h`?"),
            t('Look at its type. It stands right after `∃ h`.', 'Посмотрите на его тип: он указан сразу после `∃ h`.'),
            t('Its type is `i < xs.length`, a claim.', 'Его тип — `i < xs.length`, то есть утверждение.'),
            option(t('Evidence that position `i` exists', 'Доказательство того, что позиция `i` есть'), t('It makes access without `none` possible.', 'Благодаря ему можно обойтись без `none`.')),
            option(t('Another element of the list', 'Ещё один элемент списка'), t('Its type is a comparison, not `Nat`.', 'Его тип — сравнение, а не `Nat`.')),
            option(t('A default if the position is missing', 'Значение на случай, если позиции нет'), t('With `h`, the position cannot be missing.', 'Если есть `h`, позиция не может отсутствовать.')), key='bound-proof'),
       fill(t('Which position proves `Located [6, 9] 9`?', 'Какая позиция доказывает `Located [6, 9] 9`?'), '[6, 9][___]? = some 9', '1',
            t('Find the nine and count from zero.', 'Найдите девятку и считайте с нуля.'),
            t('Six stands at position zero.', 'Шестёрка стоит на позиции ноль.'),
            t('Position one is in range and holds nine.', 'Позиция один существует, и на ней стоит девятка.'), ('0', '1', '2')))

lesson('earlier', t('Compare with everything before', 'Сравниваем со всем, что было раньше'), 'index bounded',
       t('`xs.take i` contains the first `i` elements, at positions `0` to `i - 1`. Position `i` itself is not among them, although the same value may have occurred earlier. So this definition compares every element with all earlier ones.\n\nBefore you accept such a definition, test the ends. At position zero there are no earlier elements. An empty list has no positions at all.',
         '`xs.take i` содержит первые `i` элементов, то есть позиции от `0` до `i - 1`. Сама позиция `i` не входит, хотя такое же значение могло встретиться раньше. Поэтому здесь каждый элемент сравнивается со всеми предыдущими.\n\nПрежде чем принять такое определение, проверьте крайние случаи. На позиции ноль предыдущих элементов нет. В пустом списке вообще нет позиций.'),
       '''def EarlierSmaller (xs : List Nat) : Prop :=
  ∀ i (h : i < xs.length),
    ∀ x ∈ xs.take i, x < xs[i]'h

#eval [2, 5, 9].take 2''',
       read(t('Take `xs = [2, 5, 9]` and `i = 2`. Which numbers are compared with nine?', 'Пусть `xs = [2, 5, 9]` и `i = 2`. Какие числа сравниваются с девяткой?'),
            t('Look at the output of the last line.', 'Посмотрите, что выведет последняя строка.'),
            t('Take the first two elements.', 'Возьмите первые два элемента.'),
            option(t('Two and five', 'Два и пять'), t('Both stand before position two.', 'Оба стоят до позиции два.')),
            option(t('Two, five and nine', 'Два, пять и девять'), t('Position two itself is excluded. Nine is not less than nine.', 'Сама позиция два не входит. Девять не меньше девяти.')),
            option(t('Only five', 'Только пять'), t('The definition uses all earlier elements, not just the neighbour.', 'В определении участвуют все предыдущие элементы, а не только соседний.'))),
       sort(t('Which lists satisfy `EarlierSmaller`?', 'Какие списки удовлетворяют `EarlierSmaller`?'),
            [t('Satisfies', 'Удовлетворяет'), t('Does not', 'Нет')],
            t('Look for an earlier element that is not smaller.', 'Ищите более ранний элемент, который не меньше текущего.'),
            t('Equal neighbours already violate `<`.', 'Знак `<` нарушают уже два равных соседа.'),
            t('Reject `[2, 2]` and `[2, 9, 5]`. A list with fewer than two elements has nothing to compare.', 'Не подходят `[2, 2]` и `[2, 9, 5]`. Если элементов меньше двух, сравнивать нечего.'),
            item('`[2, 5, 9]`', 0, t('Every element is greater than all earlier ones.', 'Каждый элемент больше всех предыдущих.')),
            item('`[2, 2]`', 1, t('Two is not less than two.', 'Два не меньше двух.')),
            item('`[]`', 0, t('There is no position to check.', 'Нет ни одной позиции для проверки.')),
            item('`[3]`', 0, t('Position zero has no earlier elements.', 'Перед позицией ноль ничего нет.')),
            item('`[2, 9, 5]`', 1, t('Nine stands before five.', 'Девятка стоит перед пятёркой.'))))

term('subset', 'xs ⊆ ys', t('Every member occurs', 'Все элементы встречаются'),
     t('Every member of `xs` also occurs in `ys`. Order and the number of repetitions are not compared.',
       'Каждый элемент `xs` встречается и в `ys`. Порядок и число повторов не сравниваются.'),
     'example : [2, 2] ⊆ [2] := by decide', t('Two copies on the left need only one on the right.', 'Двум копиям слева достаточно одной справа.'))
term('sublist', 'xs.Sublist ys', t('Subsequence', 'Подпоследовательность'),
     t('`xs` arises from `ys` by deleting zero or more elements. The remaining order is kept.',
       '`xs` получается из `ys` удалением нуля или более элементов. Порядок остальных сохраняется.'),
     'example : [2, 4].Sublist [2, 3, 4] := by decide', t('Delete the three.', 'Удаляем тройку.'))
lesson('list-order', t('Does order survive? Do repetitions?', 'Сохраняются ли порядок и повторы?'), 'subset sublist membership',
       t('“This list is contained in that one” can mean several things. `⊆` looks only at which values occur. `Sublist` also respects order and repetitions, because it only allows deletions.\n\nBetween them lies a third relation: enough copies of every value, in any order. The second line expresses it with `count`, the number of occurrences. Larger libraries call it `Subperm`. Each row of the table satisfies its own relation but not a stronger one.',
         'Фраза «этот список содержится в том» может означать разное. `⊆` учитывает лишь то, какие значения встречаются. `Sublist` сохраняет ещё порядок и повторы, потому что разрешает только удалять элементы.\n\nМежду ними есть третье отношение: каждого значения хватает, но порядок может быть любым. Вторая строка выражает его через `count` — число вхождений. В больших библиотеках оно называется `Subperm`. Пример в каждой строке таблицы удовлетворяет своему отношению, но не более сильному.'),
       '''#check [2, 2] ⊆ [2]
#check ∀ a, [3, 2].count a ≤ [2, 3, 4].count a
#check [2, 4].Sublist [2, 3, 4]''',
       sort(t('Find the strongest relation from the first list to the second.', 'Найдите самое сильное отношение первого списка ко второму.'),
            ['`Sublist`', t('Enough copies, any order', 'Копий хватает, порядок любой'), t('Only `⊆`', 'Только `⊆`')],
            t('Try to delete elements of the second list first.', 'Сначала попробуйте удалить элементы второго списка.'),
            t('If the order does not fit, count the copies of each value.', 'Если порядок не подходит, посчитайте копии каждого значения.'),
            t('Deletion works for `[2, 4]` and `[4, 4]`. The order is wrong for `[3, 2]` and `[5, 4, 4]`. One copy is missing for `[2, 2]`.', 'Удалением получаются `[2, 4]` и `[4, 4]`. У `[3, 2]` и `[5, 4, 4]` другой порядок. Для `[2, 2]` не хватает одной копии.'),
            item(t('`[2, 4]` in `[2, 3, 4]`', '`[2, 4]` в `[2, 3, 4]`'), 0, t('Delete the three.', 'Удалите тройку.')),
            item(t('`[3, 2]` in `[2, 3, 4]`', '`[3, 2]` в `[2, 3, 4]`'), 1, t('Both values are there, but in the other order.', 'Оба значения есть, но в другом порядке.')),
            item(t('`[2, 2]` in `[2]`', '`[2, 2]` в `[2]`'), 2, t('The second list has only one two.', 'Во втором списке только одна двойка.')),
            item(t('`[4, 4]` in `[4, 5, 4]`', '`[4, 4]` в `[4, 5, 4]`'), 0, t('Delete the five. Both fours keep their order.', 'Удалите пятёрку. Обе четвёрки остаются по порядку.')),
            item(t('`[5, 4, 4]` in `[4, 5, 4]`', '`[5, 4, 4]` в `[4, 5, 4]`'), 1, t('There are enough copies, but the five stands first.', 'Копий хватает, но пятёрка стоит первой.'))),
       read(t('A program sorts a log and proves `old ⊆ new`. Which failure stays possible?', 'Программа сортирует журнал и доказывает `old ⊆ new`. Какая ошибка остаётся возможной?'),
            t('Ask what `⊆` does not compare.', 'Вспомните, чего не сравнивает `⊆`.'),
            t('Suppose a value occurs twice in the old log.', 'Пусть некоторое значение встречается в старом журнале дважды.'),
            option(t('One of two equal entries was lost.', 'Одна из двух одинаковых записей потеряна.'), t('A single copy in `new` already satisfies `⊆`.', 'Для `⊆` достаточно одной копии в `new`.')),
            option(t('A value from the old log is missing entirely.', 'Какое-то значение из старого журнала полностью исчезло.'), t('This would contradict `old ⊆ new`.', 'Это противоречило бы `old ⊆ new`.')),
            option(t('None, the logs are equal.', 'Никакая: журналы равны.'), t('The relation compares neither order nor repetitions, and `new` may contain more.', 'Отношение не сравнивает ни порядок, ни повторы, а в `new` может быть и лишнее.')), key='lost-copy'),
       table=table([t('Relation', 'Отношение'), t('What survives', 'Что сохраняется'), t('Example', 'Пример')],
                   ['`xs ⊆ ys`', t('Which values occur', 'Какие значения встречаются'), t('`[2, 2]` in `[2]`', '`[2, 2]` в `[2]`')],
                   ['`xs.Subperm ys`', t('Values and enough copies', 'Значения и достаточное число копий'), t('`[3, 2]` in `[2, 3, 4]`', '`[3, 2]` в `[2, 3, 4]`')],
                   ['`xs.Sublist ys`', t('Copies and order', 'Копии и порядок'), t('`[2, 4]` in `[2, 3, 4]`', '`[2, 4]` в `[2, 3, 4]`')]))

term('append', '++', t('Append', 'Соединение списков'),
     t('`xs ++ ys` lists all elements of `xs`, followed by all elements of `ys`.', '`xs ++ ys` содержит все элементы `xs`, а за ними все элементы `ys`.'),
     '#eval [1, 2] ++ [5]', t('The result is `[1, 2, 5]`.', 'Получаем `[1, 2, 5]`.'))
term('prefix', 'xs <+: ys', t('Prefix', 'Префикс'),
     t('`ys` starts with `xs`: there is a list `rest` with `xs ++ rest = ys`. It may be empty.',
       '`ys` начинается с `xs`: существует список `rest`, для которого `xs ++ rest = ys`. Он может быть пустым.'),
     '#check [2] <+: [2, 7]', t('Here the rest is `[7]`.', 'Здесь остаток — `[7]`.'))
term('suffix', 'xs <:+ ys', t('Suffix', 'Суффикс'),
     t('`ys` ends with `xs`: there is a list `rest` with `rest ++ xs = ys`. It may be empty.',
       '`ys` заканчивается на `xs`: существует список `rest`, для которого `rest ++ xs = ys`. Он может быть пустым.'),
     '#check [7] <:+ [2, 7]', t('Here the rest is `[2]`.', 'Здесь остаток — `[2]`.'))
lesson('prefix', t('Beginning and end of a list', 'Начало и конец списка'), 'append prefix suffix',
       t('`++` joins two lists. A prefix is an unbroken beginning: `xs <+: ys` means that `ys` equals `xs ++ rest` for some `rest`. A suffix `xs <:+ ys` is an unbroken end.\n\nA log to which entries are only appended has its older version as a prefix. The rest may be empty, so every list is a prefix of itself. A prefix alone does not show growth.',
         '`++` соединяет два списка. Префикс — это непрерывное начало: `xs <+: ys` означает, что `ys` равен `xs ++ rest` для некоторого `rest`. Суффикс `xs <:+ ys` — непрерывный конец.\n\nЕсли в журнал только дописывают в конец, его прежняя версия — префикс новой. Остаток может быть пустым, поэтому каждый список — префикс самого себя. Один лишь префикс не доказывает, что журнал вырос.'),
       '''theorem logGrows (old new : List Nat) :
    old <+: old ++ new := ⟨new, rfl⟩

#check [2, 3] <+: [2, 3, 4]
#check [3, 4] <:+ [2, 3, 4]''',
       sort(t('Compare each list with `[2, 3, 4]`.', 'Сравните каждый список с `[2, 3, 4]`.'),
            [t('Prefix', 'Префикс'), t('Suffix', 'Суффикс'), t('Neither', 'Ни то ни другое')],
            t('A prefix starts at position zero. A suffix ends at the last position.', 'Префикс начинается с позиции ноль. Суффикс заканчивается последней позицией.'),
            t('Neither may skip an element.', 'Пропускать элементы нельзя ни там, ни там.'),
            t('`[2, 3]` is a prefix. `[3, 4]` and `[4]` are suffixes. The other two skip an element or touch neither end.', '`[2, 3]` — префикс, `[3, 4]` и `[4]` — суффиксы. Два других списка либо пропускают элемент, либо не касаются края.'),
            item('`[2, 3]`', 0, t('The rest is `[4]`.', 'Остаток — `[4]`.')),
            item('`[3, 4]`', 1, t('The two stands before it.', 'Перед ним стоит двойка.')),
            item('`[2, 4]`', 2, t('It is a `Sublist`, but it skips the three.', 'Это `Sublist`, но тройка пропущена.')),
            item('`[4]`', 1, t('One last element is a suffix.', 'Один последний элемент — тоже суффикс.')),
            item('`[3]`', 2, t('It touches neither the beginning nor the end.', 'Не касается ни начала, ни конца.'))),
       read(t('A server guarantees `old <+: now` for its log. Can the log be unchanged?', 'Сервер гарантирует для своего журнала `old <+: now`. Мог ли журнал остаться прежним?'),
            t('Try the empty rest.', 'Возьмите пустой остаток.'),
            t('Appending the empty list leaves the log as it was.', 'Если дописать пустой список, журнал не изменится.'),
            option(t('Yes', 'Да'), t('Every list is a prefix of itself. Growth would need an additional condition.', 'Каждый список — префикс самого себя. Для роста нужно дополнительное условие.')),
            option(t('No, something was appended.', 'Нет, что-то было добавлено.'), t('The appended part may be empty.', 'Добавленная часть может быть пустой.')),
            option(t('No, old entries may have changed.', 'Нет, старые записи могли измениться.'), t('A prefix keeps every old entry in its place.', 'В префиксе каждая старая запись остаётся на своём месте.')), key='unchanged'),
       choose(t('Which claim says that the old log was kept and at least one entry was added?', 'Какое утверждение говорит, что старый журнал сохранён и добавлена хотя бы одна запись?'),
              t('Combine a prefix with a second condition.', 'Соедините префикс со вторым условием.'),
              t('Exclude the case in which both lists are equal.', 'Исключите случай, когда списки равны.'),
              option('old <+: now ∧ old ≠ now', t('With an empty rest the lists would be equal.', 'При пустом остатке списки были бы равны.')),
              option('old <+: now ∨ old ≠ now', t('Either part alone would do. A completely different log satisfies the second.', 'Здесь достаточно одной части. Второй удовлетворяет и совершенно другой журнал.')),
              option('old ⊆ now ∧ old ≠ now', t('Then old entries could be moved around.', 'Тогда старые записи можно было бы переставить.')), key='growth'))

chapter('cases', t('Follow every case', 'Разбираем каждый случай'),
        t('Unfold definitions branch by branch. Then see what list operations keep, transform and count.',
          'Раскрываем определения ветвь за ветвью. Затем смотрим, что операции над списками оставляют, преобразуют и считают.'), 'logic')

term('leading-dot', '.some 4', t('Constructor by expected type', 'Конструктор по ожидаемому типу'),
     t('If Lean already knows the expected type, you can omit it before the dot. For an expected `Option Nat`, `.some 4` means `Option.some 4`.',
       'Если Lean уже знает ожидаемый тип, перед точкой его можно не писать. Там, где ожидается `Option Nat`, `.some 4` означает `Option.some 4`.'),
     '#check (.some 4 : Option Nat)', t('With another expected type, the same spelling could mean something else.', 'При другом ожидаемом типе та же запись могла бы означать другое.'))
term('truth', 'True', t('The claims True and False', 'Утверждения True и False'),
     t('`True` always holds and requires nothing. `False` never holds. Do not confuse them with the Boolean values `true` and `false`.',
       '`True` верно всегда и ничего не требует, `False` не верно никогда. Не путайте их с логическими значениями `true` и `false`.'),
     'example : True := trivial', t('The proof is called `trivial`.', 'Его доказательство называется `trivial`.'))
lesson('predicate-cases', t('A property defined by cases', 'Свойство, заданное по случаям'), 'leading-dot truth predicate match inductive',
       t('A predicate can give a different claim for every constructor. To read `Permitted 4 (.dot 3)`, find the matching line and replace `limit` and `n`. You get `3 < 4`.\n\nLines with a common right side can be joined, as for `.gap` and `.edge`. `True` means “no condition”, `False` means “never permitted”. The two dots in `.note ..` ignore all remaining arguments.\n\nA leading dot omits the type. Lean expects a `Mark` here, so `.gap` means `Mark.gap`.',
         'Предикат может давать своё утверждение для каждого конструктора. Чтобы прочитать `Permitted 4 (.dot 3)`, найдите подходящую строку и подставьте `limit` и `n`. Получится `3 < 4`.\n\nСтроки с одинаковой правой частью можно объединить, как для `.gap` и `.edge`. `True` означает «без условий», `False` — «никогда не разрешено». Две точки в `.note ..` пропускают все остальные аргументы.\n\nТочка в начале заменяет имя типа. Здесь Lean ожидает `Mark`, поэтому `.gap` означает `Mark.gap`.'),
       '''inductive Mark where
  | dot (shade : Nat)
  | gap
  | edge
  | note (page line : Nat)

def Permitted (limit : Nat) : Mark → Prop
  | .dot n => n < limit
  | .gap | .edge => True
  | .note .. => False''',
       choose(t('Which claim is `Permitted 4 (.dot 3)`?', 'Какое утверждение означает `Permitted 4 (.dot 3)`?'),
              t('Use the line for `.dot`.', 'Возьмите строку для `.dot`.'),
              t('Replace `n` by three and `limit` by four.', 'Подставьте три вместо `n` и четыре вместо `limit`.'),
              option('3 < 4', t('The number in the mark is compared with the limit.', 'Число из отметки сравнивается с границей.')),
              option('4 < 3', t('The limit stands on the right.', 'Граница стоит справа.')),
              option('True', t('For a dot there is a condition. It happens to hold here.', 'Для точки условие есть. Просто здесь оно выполнено.'))),
       sort(t('The limit is four. Which marks are permitted?', 'Граница равна четырём. Какие отметки разрешены?'),
            [t('Permitted', 'Разрешена'), t('Not permitted', 'Не разрешена')],
            t('Find the matching line for each mark.', 'Для каждой отметки найдите подходящую строку.'),
            t('Then decide whether the claim on the right holds.', 'Затем решите, верно ли утверждение справа.'),
            t('A shade must be less than four. `.gap` and `.edge` are always permitted, `.note` never.', 'Оттенок должен быть меньше четырёх. `.gap` и `.edge` разрешены всегда, `.note` — никогда.'),
            item('`.dot 3`', 0, t('`3 < 4` holds.', '`3 < 4` верно.')),
            item('`.dot 4`', 1, t('`4 < 4` does not hold.', '`4 < 4` неверно.')),
            item('`.gap`', 0, t('This line gives `True`.', 'Эта строка даёт `True`.')),
            item('`.note 1 2`', 1, t('This line gives `False`, whatever the page and line are.', 'Эта строка даёт `False` при любых странице и строке.'))),
       read(t('A definition ends with the line `| _ => True`. Why should a reader stop there?', 'Определение заканчивается строкой `| _ => True`. Почему на ней стоит задержаться?'),
            t('Ask which inputs reach the last line.', 'Спросите себя, какие аргументы попадают в последнюю строку.'),
            t('`True` promises nothing about them.', '`True` ничего о них не обещает.'),
            option(t('All remaining cases are unrestricted.', 'Все остальные случаи ничем не ограничены.'), t('Find out which constructors are left over. A new constructor would land here as well.', 'Выясните, какие конструкторы остались. Сюда же попадёт и новый конструктор.')),
            option(t('All cases are unrestricted.', 'Все случаи ничем не ограничены.'), t('Earlier lines take precedence for their patterns.', 'Для своих образцов раньше сработают предыдущие строки.')),
            option(t('The definition is not finished.', 'Определение не закончено.'), t('It is complete. The last line is a deliberate choice.', 'Оно закончено. Последняя строка — осознанный выбор.')), key='fallback'))

term('if-let', 'if let', t('Match in a condition', 'Образец в условии'),
     t('`if let some n := o then a else b` uses `n` in `a` when `o` matches the pattern. Otherwise the result is `b`.',
       '`if let some n := o then a else b`: если `o` подходит под образец, в `a` доступно имя `n`. Иначе результат — `b`.'),
     '#eval if let some n := (some 3 : Option Nat) then n + 1 else 0', t('The pattern matches, so the result is `4`.', 'Образец подходит, поэтому получаем `4`.'))
term('named-if', 'if h : P', t('Condition with a named proof', 'Условие с именем доказательства'),
     t('In the first branch `h` proves `P`. In the second branch `h` proves `¬ P`.', 'В первой ветви `h` доказывает `P`, во второй `h` доказывает `¬ P`.'),
     '#eval if h : 2 < 5 then ([4, 6, 8, 1, 3][2]\'(h)) else 0', t('The proof allows access at position two.', 'Доказательство разрешает обратиться к позиции два.'))
lesson('bind-cases', t('What does each branch know?', 'Что известно в каждой ветви?'), 'if-let named-if match wildcard',
       t('A `match` can examine two values at once. Each line then describes a combination, and the first matching line wins.\n\n`if let some n := o` is a short match with one interesting case. The name `n` exists only in the first branch.\n\n`if h : P` gives a name to the evidence. In the first branch `h` proves `P`. In the second branch the same name proves `¬ P`. That is why `safeGet` may read the element without returning an `Option`.',
         '`match` может разбирать сразу два значения. Тогда каждая строка описывает одно сочетание, и срабатывает первая подходящая.\n\n`if let some n := o` — краткое сопоставление с одним интересным случаем. Имя `n` существует только в первой ветви.\n\n`if h : P` даёт имя доказательству. В первой ветви `h` доказывает `P`, а во второй то же имя доказывает `¬ P`. Поэтому `safeGet` может прочитать элемент, не возвращая `Option`.'),
       '''def total (a b : Option Nat) : Nat :=
  match a, b with
  | some x, some y => x + y
  | some x, none => x
  | none, _ => 0

def orZero (o : Option Nat) : Nat :=
  if let some n := o then n else 0

def safeGet (xs : List Nat) (i : Nat) : Nat :=
  if h : i < xs.length then xs[i]'h else 0''',
       read(t('What is `total none (some 4)`?', 'Чему равно `total none (some 4)`?'),
            t('Read the lines from top to bottom.', 'Читайте строки сверху вниз.'),
            t('The first value is `none`. Only one line accepts that.', 'Первое значение — `none`. Для него подходит только одна строка.'),
            option('0', t('The last line ignores the second value. The four is lost.', 'Последняя строка не учитывает второе значение. Четвёрка теряется.')),
            option('4', t('No line treats this combination like that. Compare it with the second line.', 'Такой строки нет. Сравните со второй строкой.')),
            option('none', t('The function returns a `Nat`.', 'Функция возвращает `Nat`.'))),
       choose(t('In the second branch of `safeGet`, what is the type of `h`?', 'Какой тип у `h` во второй ветви `safeGet`?'),
              t('The second branch runs when the condition fails.', 'Вторая ветвь выбирается, если условие не выполнено.'),
              t('Negate the whole condition.', 'Поставьте отрицание перед всем условием.'),
              option('¬ (i < xs.length)', t('Here `h` proves that the position is out of range.', 'Здесь `h` доказывает, что позиция выходит за границу.')),
              option('i < xs.length', t('This is its type in the first branch.', 'Такой тип у него в первой ветви.')),
              option('i = xs.length', t('The position may also lie further out.', 'Позиция может находиться и дальше.'))),
       read(t('`safeGet xs 5` returned zero. What do you know?', '`safeGet xs 5` вернула ноль. Что из этого следует?'),
            t('Zero can come from either branch.', 'Ноль может получиться в любой из ветвей.'),
            t('Consider a list whose element at position five is zero.', 'Представьте список, где на позиции пять стоит ноль.'),
            option(t('Position five is missing or holds zero.', 'Позиции пять нет, или на ней стоит ноль.'), t('The function merges both situations. `xs[5]?` would keep them apart.', 'Функция объединяет оба случая. А `xs[5]?` позволил бы их различить.')),
            option(t('The list has at most five elements.', 'В списке не больше пяти элементов.'), t('A long list may contain zero at this position.', 'В длинном списке на этом месте может стоять ноль.')),
            option(t('Position five holds zero.', 'На позиции пять стоит ноль.'), t('For a short list the second branch also gives zero.', 'Для короткого списка вторая ветвь тоже даёт ноль.')), key='merged'))

term('short-fun', '(· + 1)', t('Function with a placeholder', 'Функция с точкой-заполнителем'),
     t('The dot stands for the argument. `(· + 1)` means `fun x => x + 1`, and `(·.length)` reads the length of its argument.',
       'Точка обозначает аргумент. `(· + 1)` означает `fun x => x + 1`, а `(·.length)` берёт длину аргумента.'),
     '#eval [4, 8].map (· * 2)', t('Each element is doubled: `[8, 16]`.', 'Каждый элемент удваивается: `[8, 16]`.'))
lesson('short-functions', t('Functions written in a few characters', 'Функции в несколько символов'), 'short-fun lambda method leading-dot',
       t('Specifications often pass small functions. The centred dot marks the place of the argument: `(· + 1)` means `fun x => x + 1`. With a field, `(·.reading)` reads that field of its argument.\n\nA longer function can follow `fun` with several cases, just like `match`.\n\nWhen you see `ms.map f`, ask what `f` keeps. Two different records can have the same projected value.',
         'В спецификациях часто передают небольшие функции. Точка посередине строки отмечает место аргумента: `(· + 1)` означает `fun x => x + 1`. Запись `(·.reading)` читает это поле у аргумента.\n\nБолее длинная функция может после `fun` перечислять случаи, как в `match`.\n\nВстретив `ms.map f`, спросите себя, что сохраняет `f`. У двух разных записей может оказаться одинаковое значение выбранного поля.'),
       '''#eval [3, 8].map (· + 1)
#eval [dark, shining].map (·.reading)
#eval [some 4, none].map fun
  | some n => n
  | none => 0''',
       choose(t('Write `(· ≥ 5)` in full.', 'Запишите `(· ≥ 5)` полностью.'),
              t('Replace the dot by a name.', 'Замените точку именем.'),
              t('Introduce the name with `fun` and keep it on the left of the comparison.', 'Введите имя с помощью `fun` и оставьте его слева от знака сравнения.'),
              option('fun n => n ≥ 5', t('The argument stands where the dot was.', 'Аргумент стоит там, где была точка.')),
              option('fun n => 5 ≥ n', t('Here the two sides are swapped.', 'Здесь стороны переставлены.')),
              option('fun n => n = 5', t('Numbers above five must be accepted too.', 'Числа больше пяти тоже должны подходить.'))),
       read(t('The records `dark` and `shining` are different. What does the second line print?', 'Записи `dark` и `shining` различны. Что выведет вторая строка?'),
            t('Only one field is read.', 'Читается только одно поле.'),
            t('`shining` copied its reading from `dark`.', 'Показание в `shining` скопировано из `dark`.'),
            option('[7, 7]', t('The projection forgets the light. The results repeat although the records differ.', 'Проекция не учитывает свет. Результаты повторяются, хотя записи различны.')),
            option('[7]', t('`map` returns one result for every element. It does not remove repetitions.', '`map` возвращает по одному результату на каждый элемент и не удаляет повторы.')),
            option('[false, true]', t('This would be the result of `(·.lit)`.', 'Такой результат дала бы `(·.lit)`.'))),
       read(t('What does the last command print?', 'Что выведет последняя команда?'),
            t('Apply the function to both elements.', 'Примените функцию к обоим элементам.'),
            t('The second element uses the line for `none`.', 'Для второго элемента подходит строка с `none`.'),
            option('[4, 0]', t('Every element gives exactly one result.', 'Каждый элемент даёт ровно один результат.')),
            option('[4]', t('`map` never drops an element.', '`map` никогда не отбрасывает элементы.')),
            option('[some 4, 0]', t('The first line returns the number itself.', 'Первая строка возвращает само число.')), key='by-cases'))

term('bool-ops', '&& || !', t('Boolean operations', 'Логические операции'),
     t('`&&`, `||` and `!` compute with `Bool` values. `∧`, `∨` and `¬` build claims.', '`&&`, `||` и `!` вычисляют значения типа `Bool`, а `∧`, `∨` и `¬` строят утверждения.'),
     '#eval !(2 == 3) && true', t('This computes the value `true`.', 'Вычисление даёт `true`.'))
term('decide', 'decide P', t('From claim to test', 'От утверждения к проверке'),
     t('For a claim that Lean can decide, `decide P` is `true` exactly when `P` holds.', 'Если Lean умеет проверять утверждение, `decide P` равно `true` в точности тогда, когда `P` верно.'),
     '#eval decide (3 < 5)', t('The claim holds, so the result is `true`.', 'Утверждение верно, поэтому получаем `true`.'))
lesson('bool-or-prop', t('A test or a claim?', 'Проверка или утверждение?'), 'bool-ops decide bool prop beq',
       t('You know that `4 == 7` computes a `Bool`, while `4 = 7` is a claim. The same split runs through all of logic: `&&`, `||`, `!` and `!=` compute, while `∧`, `∨`, `¬` and `≠` state something.\n\n`decide P` turns a claim into a test, if Lean knows how to check it. In the other direction, a Boolean `b` in the place of a claim means `b = true`. Lean inserts both conversions itself.\n\nFor numbers, `==` agrees with `=`. For a type with its own `==`, check this first.',
         'Вы уже знаете, что `4 == 7` вычисляет `Bool`, а `4 = 7` — утверждение. То же различие есть во всей логике: `&&`, `||`, `!` и `!=` вычисляют, а `∧`, `∨`, `¬` и `≠` что-то утверждают.\n\n`decide P` превращает утверждение в проверку, если Lean умеет его проверить. И наоборот: логическое значение `b` на месте утверждения означает `b = true`. Оба преобразования Lean вставляет сам.\n\nДля чисел `==` согласовано с `=`. Если же у типа собственное `==`, сначала это проверьте.'),
       '''#check (3 < 5 ∧ 2 = 2)
#check (decide (3 < 5) && 2 == 2)

theorem testMeaning (n : Nat) :
    decide (n < 5) = true ↔ n < 5 :=
  decide_eq_true_iff''',
       sort(t('Here `a` and `b` have type `Bool`. Sort the expressions by type.', 'Здесь `a` и `b` — значения типа `Bool`. Распределите выражения по типам.'),
            ['`Bool`', '`Prop`'],
            t('Look at the outermost sign.', 'Смотрите на самый внешний знак.'),
            t('Doubled signs and `!` compute a value. A single `=` always makes a claim.', 'Удвоенные знаки и `!` вычисляют значение. Одиночный знак `=` всегда даёт утверждение.'),
            t('`2 == 3`, `a && !b` and `decide (3 < 5)` compute values. The other two are claims.', '`2 == 3`, `a && !b` и `decide (3 < 5)` вычисляют значения. Остальные два — утверждения.'),
            item('`2 == 3`', 0, t('This computes `false`.', 'Вычисляется `false`.')),
            item('`a = true`', 1, t('The sign `=` states an equality.', 'Знак `=` утверждает равенство.')),
            item('`a && !b`', 0, t('Both operations return a `Bool`.', 'Обе операции возвращают `Bool`.')),
            item('`3 < 5`', 1, t('A comparison with `<` is a claim.', 'Сравнение с `<` — утверждение.')),
            item('`decide (3 < 5)`', 0, t('`decide` turns the claim into a test.', '`decide` превращает утверждение в проверку.'))),
       read(t('A theorem contains the condition `h : ready`, where `ready : Bool`. How do you read it?', 'В теореме есть условие `h : ready`, где `ready : Bool`. Как его прочитать?'),
            t('Evidence can only be given for a claim.', 'Доказательство можно дать только для утверждения.'),
            t('Lean inserts a comparison with `true`.', 'Lean вставляет сравнение с `true`.'),
            option('`ready = true`', t('The caller must show that the flag is set.', 'Нужно доказать, что флаг установлен.')),
            option(t('`ready` has some value', 'У `ready` есть какое-то значение'), t('This would hold for every flag and need no condition.', 'Это верно для любого флага, условие не понадобилось бы.')),
            option('`ready = false`', t('The conversion compares with `true`.', 'Преобразование сравнивает с `true`.')), key='flag'))

term('filter', 'xs.filter p', t('Select elements', 'Отбор элементов'),
     t('Keep the elements that pass the test `p`, unchanged and in the same order.', 'Оставляет элементы, прошедшие проверку `p`, без изменений и в прежнем порядке.'),
     '#eval [1, 6, 8].filter (· > 5)', t('The result is `[6, 8]`.', 'Получаем `[6, 8]`.'))
term('filter-map', 'xs.filterMap f', t('Select and transform', 'Отбор с преобразованием'),
     t('Apply `f` to each element. A result `some b` contributes `b`, and `none` contributes nothing.', 'Применяет `f` к каждому элементу. Результат `some b` добавляет `b`, а `none` не добавляет ничего.'),
     '#eval [some 3, none].filterMap id', t('Only the present value remains: `[3]`.', 'Остаётся только имеющееся значение: `[3]`.'))
term('flat-map', 'xs.flatMap f', t('Transform into lists and join', 'Преобразование в списки и соединение'),
     t('Apply `f` to each element. Every result is a list, and all of them are joined in order.', 'Применяет `f` к каждому элементу. Каждый результат — список, и все они соединяются по порядку.'),
     '#eval [2, 3].flatMap fun n => List.replicate n 0', t('Two zeros and three zeros give five.', 'Два нуля и три нуля вместе дают пять.'))
lesson('transform', t('What does one element contribute?', 'Что даёт один элемент?'), 'filter filter-map flat-map higher',
       t('Four operations walk through a list in order. They differ in what one element contributes. The table gives the answer for each of them.\n\n`colours` uses the version that selects and transforms at once. Every `.dot` contributes its shade, and all other marks contribute nothing. Order and repetitions are kept.',
         'Четыре операции проходят по списку по порядку. Различаются они тем, что даёт один элемент. Ответ для каждой операции — в таблице.\n\n`colours` одновременно отбирает и преобразует. Каждая точка `.dot` даёт свой оттенок, остальные отметки не дают ничего. Порядок и повторы сохраняются.'),
       '''def colours (ms : List Mark) : List Nat :=
  ms.filterMap fun
    | .dot n => some n
    | _ => none

#eval [1, 6, 8].filter (· ≥ 5)
#eval colours [.gap, .dot 5, .edge, .dot 2]
#eval [1, 2].flatMap fun n => [n, n]''',
       read(t('What does the line with `colours` print?', 'Что выведет строка с `colours`?'),
            t('Go through the four marks one by one.', 'Разберите четыре отметки по одной.'),
            t('`.gap` and `.edge` give `none` and contribute nothing.', '`.gap` и `.edge` дают `none` и ничего не добавляют.'),
            option('[5, 2]', t('The two shades remain, in their original order.', 'Остаются два оттенка в исходном порядке.')),
            option('[0, 5, 0, 2]', t('`none` contributes nothing, not zero.', '`none` не добавляет ничего, даже нуля.')),
            option('[2, 5]', t('The order of the list is kept.', 'Порядок списка сохраняется.'))),
       fill(t('Which operation keeps the numbers `[6, 8]` unchanged and drops the one?', 'Какая операция оставит числа `[6, 8]` без изменений и отбросит единицу?'), '[1, 6, 8].___ (· ≥ 5)', 'filter',
            t('The test decides, but it does not change the elements.', 'Проверка только отбирает элементы, но не меняет их.'),
            t('`map` would return three Boolean values here.', '`map` вернула бы здесь три логических значения.'),
            t('Six and eight pass the test.', 'Шесть и восемь проходят проверку.'), ('map', 'filter', 'flatMap')),
       read(t('A list has length three. Which operation can give a result of length six?', 'В списке три элемента. Какая операция может дать результат длины шесть?'),
            t('Ask how much one element may contribute.', 'Вспомните, сколько может дать один элемент.'),
            t('Only one operation lets an element contribute several values.', 'Только одна операция позволяет элементу дать несколько значений.'),
            option('`flatMap`', t('Each element may contribute a list of two.', 'Каждый элемент может дать список из двух значений.')),
            option('`filterMap`', t('Each element contributes at most one value.', 'Каждый элемент даёт не более одного значения.')),
            option('`map`', t('Each element contributes exactly one value.', 'Каждый элемент даёт ровно одно значение.')), key='length'),
       table=table([t('Operation', 'Операция'), t('One element contributes', 'Что даёт один элемент')],
                   ['`xs.map f`', t('exactly one transformed value', 'ровно одно преобразованное значение')],
                   ['`xs.filter p`', t('itself, or nothing', 'самого себя или ничего')],
                   ['`xs.filterMap f`', t('one transformed value, or nothing', 'одно преобразованное значение или ничего')],
                   ['`xs.flatMap f`', t('a whole list of values', 'целый список значений')]))

term('count', 'xs.countP p', t('Count by a test', 'Подсчёт по условию'),
     t('How many positions of `xs` pass the test `p`. Equal elements are counted each time.', 'Сколько позиций `xs` проходят проверку `p`. Одинаковые элементы считаются каждый раз.'),
     '#eval [6, 6, 1].countP (· > 5)', t('Both sixes count: `2`.', 'Считаются обе шестёрки: `2`.'))
term('any', 'xs.any p', t('Does any element pass?', 'Есть ли подходящий элемент?'),
     t('`true` if at least one element passes the test. For the empty list it is `false`.', '`true`, если проверку проходит хотя бы один элемент. Для пустого списка — `false`.'),
     '#eval [1, 7].any (· > 5)', t('Seven passes, so the result is `true`.', 'Семёрка подходит, поэтому получаем `true`.'))
lesson('count', t('What exactly is counted?', 'Что именно считается?'), 'count any decide',
       t('A contract may bound a number such as `bright ms`. To understand it, unfold one step at a time. First `colours` keeps only the `.dot` marks and takes their shades. Then `countP` counts the positions that pass the test.\n\nEqual values count separately. Marks that were dropped are not counted at all, so a small result does not tell you that the list is short.\n\nFor numbers, `sum` adds them up and `any` answers yes or no.',
         'Контракт может ограничивать величину вроде `bright ms`. Чтобы её понять, раскрывайте по одному шагу. Сначала `colours` оставляет только `.dot` и берёт их оттенки. Затем `countP` считает позиции, прошедшие проверку.\n\nОдинаковые значения считаются отдельно. Отброшенные отметки не учитываются вовсе, поэтому маленький результат не означает, что список короткий.\n\nДля чисел `sum` вычисляет сумму, а `any` отвечает «да» или «нет».'),
       '''def bright (ms : List Mark) : Nat :=
  (colours ms).countP (· ≥ 5)

#eval bright [.gap, .dot 5, .dot 5, .edge, .dot 2]
#eval [3, 3, 4].any (· ≥ 4)
#eval [3, 3, 4].sum''',
       read(t('What does the line with `bright` print?', 'Что выведет строка с `bright`?'),
            t('Compute `colours` first.', 'Сначала вычислите `colours`.'),
            t('Test the numbers in `[5, 5, 2]`.', 'Проверьте числа из `[5, 5, 2]`.'),
            option('2', t('Both fives pass the test and count separately.', 'Обе пятёрки проходят проверку и считаются отдельно.')),
            option('1', t('This is the number of different bright shades. `countP` counts positions.', 'Столько здесь различных ярких оттенков, а `countP` считает позиции.')),
            option('3', t('Two is less than five and does not pass.', 'Двойка меньше пяти и проверку не проходит.'))),
       read(t('You know `bright ms ≤ 3`. What follows for the length of `ms`?', 'Известно, что `bright ms ≤ 3`. Что это говорит о длине `ms`?'),
            t('Think of a list with a hundred `.gap` marks.', 'Представьте список из ста отметок `.gap`.'),
            t('`.gap` never reaches the counter.', '`.gap` вообще не доходит до подсчёта.'),
            option(t('Nothing follows.', 'Ничего'), t('Any number of `.gap`, `.edge`, `.note` and dark dots fits.', 'Подходит любое число `.gap`, `.edge`, `.note` и тёмных точек.')),
            option(t('At most three marks', 'Не больше трёх отметок'), t('Only bright dots are counted.', 'Считаются только яркие точки.')),
            option(t('At most three dots', 'Не больше трёх точек'), t('Dots with a shade below five are not counted.', 'Точки с оттенком меньше пяти не считаются.')), key='not-length'),
       sort(t('What kind of answer does each expression give?', 'Какой ответ даёт каждое выражение?'),
            [t('Number of positions', 'Число позиций'), t('Total', 'Сумма'), t('Yes or no', 'Да или нет')],
            t('Look at the last operation.', 'Смотрите на последнюю операцию.'),
            t('`any` returns a `Bool`. `sum` adds the values themselves.', '`any` возвращает `Bool`, а `sum` складывает сами значения.'),
            t('`countP` and the length after `filter` count positions.', '`countP` и длина после `filter` считают позиции.'),
            item('`xs.countP (· > 5)`', 0, t('It counts the positions that pass.', 'Считает подходящие позиции.')),
            item('`(xs.filter (· > 5)).length`', 0, t('It selects first and then counts. The result is the same as with `countP`.', 'Сначала отбирает, потом считает. Результат тот же, что у `countP`.')),
            item('`xs.sum`', 1, t('It adds all elements. For `[]` this is zero.', 'Складывает все элементы. Для `[]` получается ноль.')),
            item('`xs.any (· > 5)`', 2, t('The result is only a yes or a no.', 'Получается только «да» или «нет».')), key='kinds'))

term('take-drop', 'xs.take n', t('Keep or skip a beginning', 'Взять или пропустить начало'),
     t('`xs.take n` keeps the first `n` elements and `xs.drop n` skips them. A list that is too short causes no error.', '`xs.take n` оставляет первые `n` элементов, а `xs.drop n` пропускает их. Если список короче, ошибки не будет.'),
     '#eval [7, 8, 9].drop 1', t('The first element is skipped: `[8, 9]`.', 'Первый элемент пропущен: `[8, 9]`.'))
term('range', 'List.range n', t('Numbers below a bound', 'Числа меньше границы'),
     t('The list of the numbers from zero to `n - 1`. For zero it is empty.', 'Список чисел от нуля до `n - 1`. Для нуля он пуст.'),
     '#eval List.range 3', t('The result is `[0, 1, 2]`.', 'Получаем `[0, 1, 2]`.'))
lesson('slices', t('Cut, reverse and generate lists', 'Срезаем, переворачиваем и создаём списки'), 'take-drop range index',
       t('Contracts speak about “the first n entries” or “the last window”. The table collects the usual operations with their results for `xs = [7, 8, 9]`.\n\nNone of them can fail. `take` with a number that is too large returns the whole list, and `eraseIdx` at a missing position changes nothing. So always ask whether the list was long enough.',
         'В контрактах говорят о «первых n записях» или «последнем окне». В таблице собраны обычные операции и их результаты для `xs = [7, 8, 9]`.\n\nНи одна из них не завершается ошибкой. `take` со слишком большим числом вернёт весь список, а `eraseIdx` с несуществующей позицией ничего не изменит. Поэтому всегда спрашивайте себя, хватало ли длины списка.'),
       '''#eval [7, 8, 9].take 2
#eval [7, 8, 9].drop 2
#eval [7, 8, 9].eraseIdx 1
#eval List.range 4
#eval List.replicate 3 0''',
       fill(t('Get the whole list back.', 'Восстановите весь список.'), 'xs.take 2 ++ xs.___ 2 = xs', 'drop',
            t('The second part has to begin where the first one ends.', 'Вторая часть должна начинаться там, где закончилась первая.'),
            t('Skip exactly the elements that `take` kept.', 'Пропустите ровно те элементы, которые оставила `take`.'),
            t('The two parts fit together for every list, even a short one.', 'Две части складываются в исходный список, даже если он короткий.'), ('take', 'drop', 'eraseIdx')),
       read(t('A program returned `xs.take 5`. Does the result have five elements?', 'Программа вернула `xs.take 5`. В результате пять элементов?'),
            t('Try a list with two elements.', 'Возьмите список из двух элементов.'),
            t('`take` keeps what is there.', '`take` оставляет то, что есть.'),
            option(t('Only if `xs` has at least five', 'Только если в `xs` их не меньше пяти'), t('For a shorter list the result is the whole list.', 'Для более короткого списка получится весь список.')),
            option(t('Always', 'Всегда'), t('`take` does not invent missing elements.', '`take` не добавляет недостающих элементов.')),
            option(t('Never', 'Никогда'), t('For a list with five or more elements it does.', 'Если элементов пять или больше, то да.')), key='short-list'),
       read(t('What is the last element of `List.range 4`?', 'Какой элемент последний в `List.range 4`?'),
            t('The list starts at zero and has four elements.', 'Список начинается с нуля, и в нём четыре элемента.'),
            t('Count: zero, one, two, …', 'Считайте: ноль, один, два, …'),
            option('3', t('The bound itself is excluded.', 'Сама граница не входит.')),
            option('4', t('Four numbers starting at zero end at three.', 'Четыре числа, считая с нуля, заканчиваются тройкой.')),
            option('0', t('Zero is the first element.', 'Ноль — первый элемент.')), key='range-end'),
       table=table([t('Expression', 'Выражение'), t('Result', 'Результат')],
                   ['`xs.take 2`', '`[7, 8]`'], ['`xs.drop 2`', '`[9]`'], ['`xs.eraseIdx 1`', '`[7, 9]`'],
                   ['`xs.reverse`', '`[9, 8, 7]`'], ['`List.range 4`', '`[0, 1, 2, 3]`'], ['`List.replicate 3 0`', '`[0, 0, 0]`']))
