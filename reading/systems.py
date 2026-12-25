"""World 3: histories, calls that can fail, machine numbers and trust. See course.py."""
from authoring import *

world('systems', t('Systems that change and fail', 'Системы, которые меняются и дают сбои'),
      t('Read rules for possible histories, contracts of fallible calls and bounds on machine numbers. Find what Lean cannot check for you.',
        'Читаем правила возможных историй, контракты вызовов со сбоями и ограничения машинных чисел. Выясняем, чего Lean за нас не проверит.'))

chapter('histories', t('Possible histories', 'Возможные истории'),
        t('Rules describe which steps are allowed. Reconstruct a history and the direction of time.',
          'Правила описывают разрешённые шаги. Восстановим историю и направление времени.'), 'function')

lesson('relation', t('Before and after', 'До и после'), 'predicate or and',
       t('How do we describe a system that changes, if values in Lean do not change? With a relation between two states. `Step limit before after` is a claim: this single step is allowed.\n\nHere the counter may grow by one while it is below the limit, or stay as it is. Several next states can be allowed at once. The relation permits steps. It does not say that any of them happens.',
         'Как описать меняющуюся систему, если значения в Lean не меняются? С помощью отношения между двумя состояниями. `Step limit before after` — это утверждение: такой шаг разрешён.\n\nЗдесь счётчик может вырасти на единицу, пока он меньше границы, или остаться прежним. Разрешённых следующих состояний может быть несколько. Отношение разрешает шаги, но не говорит, что какой-то из них произойдёт.'),
       '''def Step (limit before after : Nat) : Prop :=
  (before < limit ∧ after = before + 1) ∨
    after = before

#check Step 2 1 2''',
       sort(t('The limit is two. Which steps are allowed?', 'Граница равна двум. Какие шаги разрешены?'),
            [t('Allowed', 'Разрешён'), t('Not allowed', 'Не разрешён')],
            t('The numbers after `Step` are the limit, the old state and the new state.', 'Числа после `Step` — граница, старое состояние и новое.'),
            t('Try both sides of `∨`.', 'Проверьте обе части `∨`.'),
            t('Staying is always allowed. Growing needs an old state below two, and only by one.', 'Остаться на месте можно всегда. Вырасти можно только на единицу и только из состояния меньше двух.'),
            item('`Step 2 1 2`', 0, t('One is below the limit, and the counter grows by one.', 'Один меньше границы, и счётчик вырос на единицу.')),
            item('`Step 2 2 3`', 1, t('At the limit the counter may no longer grow.', 'На границе счётчик больше не может расти.')),
            item('`Step 2 2 2`', 0, t('The second side allows this.', 'Это разрешает вторая часть.')),
            item('`Step 2 0 2`', 1, t('One step adds at most one.', 'За один шаг прибавляется не больше единицы.')),
            item('`Step 2 2 1`', 1, t('No side describes a decrease.', 'Ни одна часть не описывает уменьшения.'))),
       read(t('The counter is at zero and the limit is two. Must the next step increase it?', 'Счётчик равен нулю, граница — двум. Обязан ли следующий шаг его увеличить?'),
            t('Look for all allowed next states.', 'Найдите все разрешённые следующие состояния.'),
            t('`Step 2 0 0` also holds.', '`Step 2 0 0` тоже верно.'),
            option(t('No, it may also stay at zero.', 'Нет, он может и остаться нулём.'), t('The relation gives permission, not an obligation.', 'Отношение даёт разрешение, но ни к чему не обязывает.')),
            option(t('Yes, because zero is below two.', 'Да, потому что ноль меньше двух.'), t('That makes growth possible. The second side allows standing still.', 'Это делает рост возможным. Вторая часть разрешает стоять на месте.')),
            option(t('Yes, a step always changes the state.', 'Да, шаг всегда меняет состояние.'), t('This definition explicitly allows equal states.', 'Это определение прямо разрешает равные состояния.')), key='obligation'))

term('rules', 'inductive … → Prop', t('Relation defined by rules', 'Отношение, заданное правилами'),
     t('Each constructor is a rule for proving the relation. Nothing holds unless it can be built from these rules.',
       'Каждый конструктор — правило, по которому можно доказать отношение. Верно только то, что строится из этих правил.'),
     'inductive Even : Nat → Prop where\n  | zero : Even 0\n  | next {n} (h : Even n) : Even (n + 2)',
     t('With these rules you can prove `Even 4` but not `Even 3`.', 'По этим правилам можно доказать `Even 4`, но не `Even 3`.'))
term('indices', 'R a : B → Prop', t('Parameters and indices', 'Параметры и индексы'),
     t('What stands before the colon of an inductive relation stays the same in all rules. What stands after it can differ from rule to rule.',
       'То, что стоит до двоеточия в объявлении отношения, одинаково во всех правилах. То, что стоит после него, может меняться от правила к правилу.'),
     'inductive Upto (top : Nat) : Nat → Prop where\n  | zero : Upto top 0\n  | next {n} (h : Upto top n) (room : n < top) :\n      Upto top (n + 1)',
     t('`top` is fixed. The number after it varies.', '`top` не меняется, а число после него меняется.'))
lesson('walk-rules', t('Rules that build a history', 'Правила, по которым строится история'), 'rules indices cons',
       t('An inductive relation lists the rules by which it can be proved. `Walk limit log n` says: under this limit, the history `log` is possible and ends at `n`.\n\nRead each rule backwards. First look at the result after the colon, then at what the rule needs. `advance` needs evidence `prior` for the earlier history and evidence `room`. Its result has one more entry at the front of the list.\n\n`limit` stands before the first colon, so it is the same throughout a walk. The list and the number change.',
         'Индуктивное отношение перечисляет правила, по которым его можно доказать. `Walk limit log n` означает: при такой границе история `log` возможна и заканчивается числом `n`.\n\nЧитайте каждое правило с конца. Сначала посмотрите на результат после двоеточия, потом на то, что для него требуется. Правилу `advance` нужны доказательство `prior` для более ранней истории и доказательство `room`. В результате в начале списка появляется ещё одна запись.\n\n`limit` стоит до первого двоеточия, поэтому на протяжении всей истории он один и тот же. Список и число меняются.'),
       '''inductive Walk (limit : Nat) :
    List Nat → Nat → Prop where
  | start : Walk limit [] 0
  | advance {log n} (prior : Walk limit log n)
      (room : n < limit) :
      Walk limit ((n + 1) :: log) (n + 1)
  | pause {log n} (prior : Walk limit log n) :
      Walk limit (n :: log) n''',
       sort(t('Read the rule `advance`. What role does each part play?', 'Прочитайте правило `advance`. Какую роль играет каждая часть?'),
            [t('Needed first', 'Нужно заранее'), t('Result', 'Результат')],
            t('Find the last colon of the rule.', 'Найдите последнее двоеточие правила.'),
            t('Everything in brackets before it must be supplied.', 'Всё, что стоит перед ним в скобках, нужно предоставить.'),
            t('The earlier walk and the free room are needed. The longer walk is the result.', 'Нужны более ранняя история и запас до границы. Результат — более длинная история.'),
            item('`prior : Walk limit log n`', 0, t('A shorter walk must already exist.', 'Более короткая история уже должна существовать.')),
            item('`room : n < limit`', 0, t('This condition belongs to `advance` only.', 'Это условие есть только у `advance`.')),
            item('`Walk limit ((n + 1) :: log) (n + 1)`', 1, t('The new number is recorded and becomes the current one.', 'Новое число записывается и становится текущим.'))),
       read(t('The walk is at `n = limit`. Which rule can continue it?', 'История дошла до `n = limit`. Какое правило может её продолжить?'),
            t('Check the premises of each rule.', 'Проверьте посылки каждого правила.'),
            t('`room` would need `limit < limit`.', 'Для `room` понадобилось бы `limit < limit`.'),
            option(t('Only `pause`', 'Только `pause`'), t('It asks for nothing but the earlier walk.', 'Ему не нужно ничего, кроме более ранней истории.')),
            option(t('Only `advance`', 'Только `advance`'), t('Its premise `room` cannot be proved here.', 'Его посылку `room` здесь доказать нельзя.')),
            option(t('`pause` and `advance`', '`pause` и `advance`'), t('At the limit there is no room left.', 'На границе запаса больше нет.')), key='at-limit'),
       read(t('Suppose `Walk 5 log 3` is given. What is fixed for the whole history?', 'Пусть дано `Walk 5 log 3`. Что неизменно на протяжении всей истории?'),
            t('Look at the first line of the declaration.', 'Посмотрите на первую строку объявления.'),
            t('Which argument stands before the colon?', 'Какой аргумент стоит до двоеточия?'),
            option(t('The limit five', 'Граница пять'), t('Every rule uses the same `limit`.', 'Во всех правилах один и тот же `limit`.')),
            option(t('The number three', 'Число три'), t('This is only the last state of this history.', 'Это лишь последнее состояние этой истории.')),
            option(t('The list `log`', 'Список `log`'), t('Earlier walks have shorter lists.', 'У более ранних историй списки короче.')), key='fixed'))

lesson('derivation', t('Rebuild the history step by step', 'Восстанавливаем историю по шагам'), 'rules leading-dot',
       t('A proof of `Walk` is a nested expression: every rule contains the walk before it. Read from the inside out. The table lists the steps. The words `by decide` prove the small comparisons `0 < 2` and `1 < 2`.\n\nTo show that something is not a walk, compare it with the result of every rule. If none fits, or if its premises cannot be met, there is no derivation. Nothing outside the rules is possible.',
         'Доказательство `Walk` — это вложенное выражение: каждое правило содержит предыдущую историю. Читайте изнутри наружу. Шаги перечислены в таблице. Слова `by decide` доказывают простые сравнения `0 < 2` и `1 < 2`.\n\nЧтобы показать, что некая история невозможна, сравните её с результатом каждого правила. Если ни одно не подходит или его посылки невыполнимы, вывода нет. Ничего сверх правил быть не может.'),
       '''example : Walk 2 [2, 2, 1] 2 :=
  .pause
    (.advance
      (.advance .start (by decide))
      (by decide))''',
       sort(t('Which of these can be derived?', 'Что из этого можно вывести?'),
            [t('Derivable', 'Можно'), t('Impossible', 'Нельзя')],
            t('Undo the last step.', 'Отмените последний шаг.'),
            t('The first list entry must equal the final number. Then check the rest in the same way.', 'Первая запись списка должна совпадать с последним числом. Затем так же проверьте остаток.'),
            t('Two of them fit: the empty start, and one pause followed by an advance.', 'Подходят два: пустое начало и пауза, за которой следует рост.'),
            item('`Walk 2 [] 0`', 0, t('This is the rule `start`.', 'Это правило `start`.')),
            item('`Walk 2 [1, 0] 1`', 0, t('First `pause` at zero, then `advance`.', 'Сначала `pause` на нуле, затем `advance`.')),
            item('`Walk 2 [2] 2`', 1, t('Two cannot be reached in one step from zero.', 'За один шаг из нуля до двух не дойти.')),
            item('`Walk 2 [3, 2, 1] 3`', 1, t('The last advance would start at the limit.', 'Последний рост начинался бы на самой границе.')),
            item('`Walk 2 [1] 0`', 1, t('Each rule with a nonempty list records the final number first.', 'В каждом правиле с непустым списком первой записано последнее число.'))),
       read(t('Which rule was used last in a derivation of `Walk 2 [2, 2, 1] 2`?', 'Какое правило применено последним в выводе `Walk 2 [2, 2, 1] 2`?'),
            t('The last rule stands outermost.', 'Последнее правило стоит снаружи.'),
            t('Before it, the list was `[2, 1]` and the number was two.', 'До него список был `[2, 1]`, а число — два.'),
            option('`pause`', t('The number did not change, but it was recorded again.', 'Число не изменилось, но было записано ещё раз.')),
            option('`advance`', t('Then the current number after `[2, 1]` would have to be one.', 'Тогда текущим числом после `[2, 1]` должна была бы быть единица.')),
            option('`start`', t('It gives only the empty list.', 'Оно даёт только пустой список.')), key='last-rule'),
       table=table([t('Rule', 'Правило'), t('List', 'Список'), t('Number', 'Число')],
                   ['`start`', '`[]`', '`0`'], ['`advance`', '`[1]`', '`1`'],
                   ['`advance`', '`[2, 1]`', '`2`'], ['`pause`', '`[2, 2, 1]`', '`2`']))

lesson('time-direction', t('Which end is the newest?', 'С какого конца новые записи?'), 'rules append cons',
       t('A list has no built-in time. Look at the rules. `Walk` adds with `::`, so its newest entry is on the left. `Diary` below adds with `++ [n]`, so its newest entry is on the right.\n\nCheck also what is recorded. `Walk` stores the number after the step. `Diary` stores the number before the step, and the current number is not in the list yet.\n\nSuch details decide what “the last three entries” means.',
         'Сам по себе список ничего не говорит о времени. Смотрите на правила. В `Walk` записи добавляются через `::`, поэтому самая новая стоит слева. В `Diary` ниже — через `++ [n]`, поэтому самая новая стоит справа.\n\nПроверьте и то, что именно записывается. `Walk` хранит число после шага, а `Diary` — число до шага, поэтому текущего числа в списке ещё нет.\n\nОт таких подробностей зависит, что значит «последние три записи».'),
       '''inductive Diary : List Nat → Nat → Prop where
  | start : Diary [] 0
  | tick {log n} (prior : Diary log n) :
      Diary (log ++ [n]) (n + 1)

example : Diary [0, 1] 2 := .tick (.tick .start)''',
       read(t('One more `tick` follows. What are the list and the number?', 'Выполнен ещё один `tick`. Какими станут список и число?'),
            t('The rule records the number before the step.', 'Правило записывает число до шага.'),
            t('Append two on the right. Then add one to the number.', 'Допишите двойку справа, затем увеличьте число на единицу.'),
            option(t('`[0, 1, 2]` and three', '`[0, 1, 2]` и три'), t('Two is recorded. Three is the current number and not in the list.', 'Записана двойка. Текущее число — три, и его в списке нет.')),
            option(t('`[2, 0, 1]` and three', '`[2, 0, 1]` и три'), t('`++ [n]` adds on the right.', '`++ [n]` добавляет справа.')),
            option(t('`[0, 1, 3]` and three', '`[0, 1, 3]` и три'), t('The rule stores `n`, not `n + 1`.', 'Правило сохраняет `n`, а не `n + 1`.'))),
       sort(t('Which expression gives the newest entry?', 'Какое выражение даёт самую новую запись?'),
            [t('For `Walk`', 'Для `Walk`'), t('For `Diary`', 'Для `Diary`')],
            t('Find the side on which each history grows.', 'Выясните, с какой стороны растёт каждая история.'),
            t('`head?` reads the left end, `getLast?` the right end.', '`head?` читает левый конец, а `getLast?` — правый.'),
            t('`Walk` grows on the left and `Diary` on the right.', '`Walk` растёт слева, `Diary` — справа.'),
            item('`log.head?`', 0, t('`::` puts the newest entry at the front.', '`::` ставит самую новую запись в начало.')),
            item('`log.getLast?`', 1, t('`++ [n]` puts the newest entry at the end.', '`++ [n]` ставит самую новую запись в конец.')),
            item('`log.take 1`', 0, t('The first element of a walk is the newest one.', 'Первый элемент истории — самый новый.')),
            item('`log.reverse.head?`', 1, t('Reversing moves the last entry to the front.', 'После переворота последняя запись оказывается первой.')), key='newest'),
       read(t('An older version of a `Walk` log is a … of the newer one.', 'Прежняя версия журнала `Walk` — это … новой.'),
            t('New entries stand to the left of the old ones.', 'Новые записи стоят слева от старых.'),
            t('The old part is an unbroken end of the new list.', 'Старая часть — непрерывный конец нового списка.'),
            option(t('Suffix, `<:+`', 'Суффикс, `<:+`'), t('For `Diary` it would be a prefix.', 'Для `Diary` это был бы префикс.')),
            option(t('Prefix, `<+:`', 'Префикс, `<+:`'), t('That fits a history that grows on the right.', 'Это верно для истории, которая растёт справа.')),
            option(t('Reversed copy', 'Перевёрнутая копия'), t('The old entries keep their order.', 'Порядок старых записей сохраняется.')), key='old-part'))

term('window', 'left ++ part ++ right', t('Window in a list', 'Окно в списке'),
     t('If `log = left ++ part ++ right`, then `part` is an unbroken piece of `log`. `left` and `right` may be empty.',
       'Если `log = left ++ part ++ right`, то `part` — непрерывная часть `log`. `left` и `right` могут быть пустыми.'),
     'example : [7, 0, 5] = [7] ++ [0] ++ [5] := rfl', t('Here `[0]` is a window of length one.', 'Здесь `[0]` — окно длины один.'))
lesson('windows', t('Every window of the history', 'Каждое окно истории'), 'window append forall',
       t('How do you say that something happens regularly? One way is to speak about all unbroken pieces of a given length. `Regular 2 log` demands a zero in every window of length two. Windows may overlap.\n\nTest three cases before you trust such a rule. A list shorter than the window has no window at all. An exact fit has one. At width zero there is an empty window, and it cannot contain a zero.\n\nThis is a claim about entries. Whether they correspond to seconds depends on what the log records.',
         'Как сказать, что нечто происходит регулярно? Например, говорить обо всех непрерывных частях заданной длины. `Regular 2 log` требует ноль в каждом окне длины два. Окна могут перекрываться.\n\nПрежде чем доверять такому правилу, проверьте три случая. Если список короче окна, окон нет совсем. Если длины совпадают, окно одно. При ширине ноль есть пустое окно, и нуля в нём быть не может.\n\nЭто утверждение о записях. Соответствуют ли они секундам, зависит от того, что попадает в журнал.'),
       '''def Regular (width : Nat) (log : List Nat) : Prop :=
  ∀ left part right, log = left ++ part ++ right →
    part.length = width → 0 ∈ part''',
       sort(t('Which claims are true?', 'Какие утверждения верны?'),
            [t('True', 'Верно'), t('False', 'Неверно')],
            t('Write down all windows of the given width.', 'Выпишите все окна заданной ширины.'),
            t('Every one of them must contain a zero. If there is none, nothing is violated.', 'В каждом должен быть ноль. Если окон нет, нарушать нечего.'),
            t('`[5, 5]` is a window without a zero, and so is the empty window. The other two claims hold.', 'Окно `[5, 5]` не содержит нуля, пустое окно — тоже. Остальные два утверждения верны.'),
            item('`Regular 2 [0, 5, 0]`', 0, t('The windows are `[0, 5]` and `[5, 0]`.', 'Окна — `[0, 5]` и `[5, 0]`.')),
            item('`Regular 2 [0, 5, 5]`', 1, t('The second window is `[5, 5]`.', 'Второе окно — `[5, 5]`.')),
            item('`Regular 4 [2, 2, 1]`', 0, t('There is no window of length four.', 'Окон длины четыре нет.')),
            item('`Regular 0 [7]`', 1, t('The empty window has length zero and contains nothing.', 'Пустое окно имеет длину ноль и ничего не содержит.'))),
       choose(t('Windows that contain a nine should be exempt. What replaces `0 ∈ part`?', 'Окна, в которых есть девятка, нужно исключить. Чем заменить `0 ∈ part`?'),
              t('Use a premise that says when the rule still applies.', 'Посылка должна говорить, когда правило всё ещё действует.'),
              t('Only windows without a nine must contain a zero.', 'Ноль обязателен только для окон без девятки.'),
              option('9 ∉ part → 0 ∈ part', t('For a window with a nine the premise fails, and nothing is demanded.', 'Для окна с девяткой посылка ложна, и ничего не требуется.')),
              option('9 ∉ part ∧ 0 ∈ part', t('This forbids the nine in every window.', 'Так девятка запрещена в каждом окне.')),
              option('9 ∈ part → 0 ∈ part', t('This demands the zero exactly in the windows that should be exempt.', 'Так ноль требуется именно в тех окнах, которые нужно исключить.'))),
       read(t('A log gets an entry only when a message arrives. What does `Regular 10 log` say about a quiet hour?', 'Запись появляется в журнале только при получении сообщения. Что говорит `Regular 10 log` о часе тишины?'),
            t('What does a window of ten contain?', 'Из чего состоит окно длины десять?'),
            t('During the quiet hour no entry is added.', 'За час тишины не добавляется ни одной записи.'),
            option(t('It says nothing.', 'Ничего'), t('Ten entries can take a second or a week.', 'Десять записей могут занять и секунду, и неделю.')),
            option(t('A zero was recorded in it.', 'За это время был записан ноль.'), t('No entry was recorded at all.', 'Не было записано вообще ничего.')),
            option(t('It is impossible.', 'Он невозможен.'), t('The claim restricts the entries, not the time between them.', 'Утверждение ограничивает записи, а не время между ними.')), key='clock'))

term('split', 'log = a ++ x :: b', t('Split at an entry', 'Разбиение по записи'),
     t('Selects one occurrence of `x`: the list `a` stands before it and `b` after it.', 'Выделяет одно вхождение `x`: список `a` стоит перед ним, а `b` — после него.'),
     'example : [5, 7, 6] = [5] ++ 7 :: [6] := rfl', t('Seven has `[5]` on its left and `[6]` on its right.', 'Слева от семёрки — `[5]`, справа — `[6]`.'))
lesson('split-event', t('What came before this event?', 'Что было до этого события?'), 'split window cons',
       t('A rule can speak about every occurrence of an event and its past. If the newest entry is on the left, then in `newer ++ x :: older` the list `older` is exactly the history before `x`.\n\nThe definition below says: whenever two was recorded, one was recorded before it. An event can occur several times. Then there are several splits, and `∀` checks each of them. The table shows all splits of `[2, 1, 2]`.',
         'Правило может говорить о каждом вхождении события и о его прошлом. Если новые записи стоят слева, то в `newer ++ x :: older` список `older` — это в точности история до `x`.\n\nОпределение ниже гласит: всякий раз, когда записана двойка, до неё уже была записана единица. Событие может встретиться несколько раз. Тогда разбиений несколько, и `∀` проверяет каждое. В таблице — все разбиения `[2, 1, 2]`.'),
       '''def AfterOne (log : List Nat) : Prop :=
  ∀ newer x older, log = newer ++ x :: older →
    x = 2 → 1 ∈ older''',
       sort(t('The newest entry is on the left. Which logs satisfy `AfterOne`?', 'Новые записи стоят слева. Какие журналы удовлетворяют `AfterOne`?'),
            [t('Satisfies', 'Удовлетворяет'), t('Does not', 'Нет')],
            t('Find every two in the list.', 'Найдите в списке каждую двойку.'),
            t('Look for a one to the right of each of them.', 'Справа от каждой из них ищите единицу.'),
            t('In `[1, 2]` and `[2, 1, 2]` nothing stands after the last two.', 'В `[1, 2]` и `[2, 1, 2]` после последней двойки ничего нет.'),
            item('`[2, 1]`', 0, t('One is older than two.', 'Единица записана раньше двойки.')),
            item('`[1, 2]`', 1, t('Here two came first.', 'Здесь двойка появилась первой.')),
            item('`[2, 1, 2]`', 1, t('The oldest two has no history at all.', 'У самой старой двойки нет никакой истории.')),
            item('`[1]`', 0, t('There is no two to check.', 'Двоек нет, проверять нечего.'))),
       read(t('Replace the rule by `∃ newer older, log = newer ++ 2 :: older ∧ 1 ∈ older`. What changes for `[2, 1, 2]`?', 'Заменим правило на `∃ newer older, log = newer ++ 2 :: older ∧ 1 ∈ older`. Что изменится для `[2, 1, 2]`?'),
            t('Now one suitable split is enough.', 'Теперь достаточно одного подходящего разбиения.'),
            t('Look at the first row of the table.', 'Посмотрите на первую строку таблицы.'),
            option(t('It becomes true.', 'Утверждение станет верным.'), t('The newest two has a one in its past. The other occurrence no longer matters.', 'У самой новой двойки в прошлом есть единица. Другое вхождение больше не важно.')),
            option(t('It stays false.', 'Утверждение останется ложным.'), t('That is the answer for “every two”. Here one suitable two is enough.', 'Так было для «каждой двойки». Здесь достаточно одной подходящей.')),
            option(t('Nothing changes for any log.', 'Ни для какого журнала ничего не изменится.'), t('For `[1]` the first version is true and the second is false.', 'Для `[1]` первая версия верна, а вторая ложна.')), key='some-split'),
       table=table(['`newer`', '`x`', '`older`'], ['`[]`', '`2`', '`[1, 2]`'], ['`[2]`', '`1`', '`[2]`'], ['`[2, 1]`', '`2`', '`[]`']))

term('reach', 'ReflTransGen R a b', t('Reachable in zero or more steps', 'Достижимость за ноль или более шагов'),
     t('In Mathlib, `Relation.ReflTransGen R a b` says that zero or more steps of `R` lead from `a` to `b`.',
       'В Mathlib `Relation.ReflTransGen R a b` означает, что от `a` к `b` ведут ноль или более шагов `R`.'),
     'inductive Steps (R : Nat → Nat → Prop) (a : Nat) : Nat → Prop where\n  | refl : Steps R a a\n  | tail {b c} (h : Steps R a b) (last : R b c) : Steps R a c',
     t('These two rules are the same as in Mathlib.', 'Те же два правила используются в Mathlib.'))
lesson('reachability', t('Possible, always, eventually', 'Возможно, всегда, когда-нибудь'), 'reach rules forall exists',
       t('`Reach` joins finitely many steps into a chain. The rule `refl` allows zero steps, so every state reaches itself. Mathlib calls the same construction `Relation.ReflTransGen`.\n\nKeep three questions apart. “Every reachable state is safe” is a `∀`. “A state can be reached” is an `∃` or one derivation. “Every run gets there eventually” is a third claim, and neither of the others implies it. Our counter may pause forever.',
         '`Reach` соединяет в цепочку конечное число шагов. Правило `refl` допускает ноль шагов, поэтому каждое состояние достижимо из самого себя. В Mathlib такая же конструкция называется `Relation.ReflTransGen`.\n\nРазличайте три вопроса. «Каждое достижимое состояние безопасно» — это `∀`. «До состояния можно дойти» — это `∃` или один вывод. «Каждое выполнение когда-нибудь до него дойдёт» — третье утверждение, и ни из одного из первых двух оно не следует. Наш счётчик может стоять на месте вечно.'),
       '''inductive Reach (limit : Nat) : Nat → Nat → Prop where
  | refl {a} : Reach limit a a
  | tail {a b c} (before : Reach limit a b)
      (last : Step limit b c) : Reach limit a c''',
       sort(t('Which claims are true?', 'Какие утверждения верны?'),
            [t('True', 'Верно'), t('False', 'Неверно')],
            t('Look for a chain of allowed steps.', 'Ищите цепочку разрешённых шагов.'),
            t('The counter never decreases. From a start within the limit it never passes the limit.', 'Счётчик никогда не уменьшается. Если в начале он не больше границы, то и дальше её не превысит.'),
            t('Zero steps are allowed, and two steps lead to two. The other states are out of reach.', 'Можно сделать ноль шагов, а за два шага дойти до двух. Остальные состояния недостижимы.'),
            item('`Reach 2 0 0`', 0, t('This is the rule `refl`.', 'Это правило `refl`.')),
            item('`Reach 2 0 2`', 0, t('Two increasing steps lead there.', 'Туда ведут два шага вверх.')),
            item('`Reach 2 0 3`', 1, t('At two there is no room to grow.', 'На двойке расти уже некуда.')),
            item('`Reach 2 2 1`', 1, t('No step decreases the counter.', 'Ни один шаг не уменьшает счётчик.'))),
       read(t('`Reach 2 0 2` is proved. Does every run arrive at two?', '`Reach 2 0 2` доказано. Каждое ли выполнение дойдёт до двух?'),
            t('Which other steps are allowed at zero?', 'Какие ещё шаги разрешены в нуле?'),
            t('The counter may repeat `Step 2 0 0` without end.', 'Счётчик может бесконечно повторять `Step 2 0 0`.'),
            option(t('No, one run can stay at zero.', 'Нет, счётчик может остаться на нуле.'), t('The derivation shows that arriving is possible. Progress would be another claim.', 'Вывод показывает, что дойти можно. Гарантия продвижения — другое утверждение.')),
            option(t('Yes, after two steps.', 'Да, за два шага.'), t('Some of the steps may be pauses.', 'Часть шагов может оказаться паузами.')),
            option(t('Yes, but we do not know when.', 'Да, но неизвестно когда.'), t('That is the claim “eventually”. It has not been proved, and here it is false.', 'Это утверждение «когда-нибудь». Оно не доказано, а здесь и вовсе ложно.')), key='progress'),
       choose(t('Which claim says that no reachable state exceeds two?', 'Какое утверждение говорит, что ни одно достижимое состояние не больше двух?'),
              t('It speaks about all states that can be reached from zero.', 'Речь обо всех состояниях, достижимых из нуля.'),
              t('Reachability is a premise, the bound is the conclusion.', 'Достижимость — посылка, граница — заключение.'),
              option('∀ b, Reach 2 0 b → b ≤ 2', t('This is a safety claim. It does not say that anything happens.', 'Это утверждение о безопасности. Оно не говорит, что хоть что-то произойдёт.')),
              option('∃ b, Reach 2 0 b ∧ b ≤ 2', t('One safe state is not enough. Zero would already do.', 'Одного безопасного состояния мало. Подошёл бы уже ноль.')),
              option('∀ b, b ≤ 2 → Reach 2 0 b', t('This says that every small state can be reached.', 'Здесь сказано, что достижимо каждое маленькое состояние.')), key='safety'))

chapter('effects', t('Calls that can fail', 'Вызовы, которые могут завершиться ошибкой'),
        t('Separate a failed call from a negative answer. Read what a contract says about each.',
          'Отличаем сбой вызова от отрицательного ответа. Читаем, что контракт говорит о каждом из них.'), 'functions')

term('except', 'Except E A', t('Result or error', 'Результат или ошибка'),
     t('A value of `Except E A` is either `.ok a` with a result of type `A` or `.error e` with an error of type `E`.',
       'Значение `Except E A` — это либо `.ok a` с результатом типа `A`, либо `.error e` с ошибкой типа `E`.'),
     '#check (.ok 5 : Except String Nat)', t('A successful result containing five.', 'Успешный результат, содержащий пять.'))
lesson('except', t('No answer, or the answer “nothing”?', 'Нет ответа или ответ «ничего нет»?'), 'except option abbrev leading-dot',
       t('A call to another system can fail. `Except String A` has two constructors: `.ok a` for a result and `.error message` for a failure.\n\nHere the result is itself optional. So `Lookup` has three kinds of answers. `.ok (some 7)` found a value. `.ok none` searched successfully and found nothing. `.error "offline"` could not search at all.\n\nRead such types from the outside in: first success or failure, then what was returned.',
         'Обращение к другой системе может не удаться. У `Except String A` два конструктора: `.ok a` — результат, `.error message` — сбой.\n\nЗдесь сам результат тоже необязателен. Поэтому у `Lookup` три вида ответов. `.ok (some 7)` — значение найдено. `.ok none` — поиск прошёл успешно, но ничего не нашлось. `.error "offline"` — выполнить поиск вообще не удалось.\n\nЧитайте такие типы снаружи внутрь: сначала успех или сбой, затем то, что вернулось.'),
       '''abbrev Lookup := Nat → Except String (Option Nat)

def shelf : Lookup
  | 0 => .ok (some 7)
  | 1 => .ok none
  | _ => .error "offline"''',
       sort(t('What does each answer of a `Lookup` tell you?', 'Что сообщает каждый ответ `Lookup`?'),
            [t('Found', 'Найдено'), t('Nothing there', 'Ничего нет'), t('Search failed', 'Поиск не удался')],
            t('First separate `.ok` and `.error`.', 'Сначала отделите `.ok` от `.error`.'),
            t('Then look inside `.ok`.', 'Затем загляните внутрь `.ok`.'),
            t('Both answers with `some` found a value, even if it is zero.', 'В обоих ответах с `some` значение найдено, даже если это ноль.'),
            item('`.ok (some 7)`', 0, t('The call succeeded and returned seven.', 'Вызов удался и вернул семь.')),
            item('`.ok none`', 1, t('The call succeeded. Its answer is that there is no value.', 'Вызов удался. Ответ: значения нет.')),
            item('`.error "offline"`', 2, t('We learn nothing about the value.', 'О самом значении мы ничего не узнали.')),
            item('`.ok (some 0)`', 0, t('Zero is a found value.', 'Ноль — найденное значение.'))),
       read(t('A program treats `.error "offline"` like `.ok none`. What can go wrong?', 'Программа обрабатывает `.error "offline"` как `.ok none`. К чему это может привести?'),
            t('What do we know after an error?', 'Что мы знаем после ошибки?'),
            t('The value may exist although the search failed.', 'Значение может существовать, хотя поиск не удался.'),
            option(t('It reports an existing value as missing.', 'Существующее значение будет считаться отсутствующим.'), t('An error says nothing about whether the value exists.', 'Ошибка не говорит, есть ли значение.')),
            option(t('Nothing, both mean the same.', 'Ни к чему: это одно и то же.'), t('One is an answer, the other is the lack of an answer.', 'Одно — ответ, другое — отсутствие ответа.')),
            option(t('It returns the text as a number.', 'Она вернёт текст вместо числа.'), t('The types prevent this.', 'Этого не допустят типы.')), key='confusion'))

term('do', 'do', t('Steps in sequence', 'Последовательность шагов'),
     t('A `do` block runs computations one after another. How a failure is handled depends on the type of the block.', 'Блок `do` выполняет вычисления одно за другим. Как обрабатывается сбой, зависит от типа блока.'),
     'def addOne (e : Except String Nat) : Except String Nat := do\n  let n ← e\n  return n + 1', t('An error in `e` becomes the result of the whole block.', 'Ошибка в `e` становится результатом всего блока.'))
term('bind-arrow', 'let x ← e', t('Take the result', 'Взять результат'),
     t('Run `e` and call its successful result `x`. If `e` fails, the rest of the block is skipped. The sign `>>=` expresses the same step.',
       'Выполняет `e` и даёт успешному результату имя `x`. Если `e` завершилось ошибкой, остаток блока пропускается. Тот же шаг выражает знак `>>=`.'),
     'def both (a b : Except String Nat) : Except String Nat := do\n  let x ← a\n  let y ← b\n  return x + y', t('The first error ends the block.', 'Первая же ошибка завершает блок.'))
lesson('do-steps', t('Run one step after another', 'Выполняем шаги по порядку'), 'do bind-arrow let except',
       t('Two lines look similar but do different things. `let result ← look i` runs a call. If it fails, the whole block returns that error. If it succeeds, `result` is what stood inside `.ok`. The line `let floor := i + 1` only names a value.\n\nIn this block, `return x` means `.ok x`. So `inspectAt` answers `true` only if a value is present and is at least `floor`.',
         'Две похожие строки делают разное. `let result ← look i` выполняет вызов. Если он не удался, весь блок возвращает эту ошибку. Если удался, `result` — то, что было внутри `.ok`. Строка `let floor := i + 1` просто даёт имя значению.\n\nВ этом блоке `return x` означает `.ok x`. Значит, `inspectAt` отвечает `true`, только если значение есть и оно не меньше `floor`.'),
       '''def inspectAt (look : Lookup) (i : Nat) :
    Except String Bool := do
  let result ← look i
  let floor := i + 1
  match result with
  | none => return false
  | some n => return decide (floor ≤ n)

#eval inspectAt shelf 0
#eval inspectAt shelf 1''',
       read(t('What is `inspectAt shelf 2`?', 'Чему равно `inspectAt shelf 2`?'),
            t('First evaluate `shelf 2`.', 'Сначала вычислите `shelf 2`.'),
            t('An error skips the rest of the block.', 'Ошибка пропускает остаток блока.'),
            option('`.error "offline"`', t('The error of the lookup is passed on unchanged.', 'Ошибка поиска передаётся дальше без изменений.')),
            option('`.ok false`', t('This would be the answer for a missing value.', 'Таким был бы ответ для отсутствующего значения.')),
            option('`.ok none`', t('A successful answer of this function contains a Boolean.', 'Успешный ответ этой функции содержит логическое значение.'))),
       read(t('`inspectAt look i` returned `.ok false`. Is the value missing?', '`inspectAt look i` вернула `.ok false`. Значит, значения нет?'),
            t('Find every line that can return `false`.', 'Найдите все строки, которые могут вернуть `false`.'),
            t('A present value may be too small.', 'Значение может быть, но оказаться слишком маленьким.'),
            option(t('Not necessarily', 'Не обязательно'), t('A value below `i + 1` gives the same answer.', 'Значение меньше `i + 1` даёт тот же ответ.')),
            option(t('Yes', 'Да'), t('The line for `some n` can return `false` as well.', 'Строка для `some n` тоже может вернуть `false`.')),
            option(t('No, it is present', 'Нет, оно есть'), t('For `none` the answer is also `false`.', 'Для `none` ответ тоже `false`.')), key='two-reasons'),
       sort(t('Which steps can end the block early?', 'Какие шаги могут прервать блок?'),
            [t('Can fail', 'Может прервать'), t('Only names a value', 'Только даёт имя')],
            t('Compare the signs after the name.', 'Сравните знаки после имени.'),
            t('The arrow runs a computation.', 'Стрелка выполняет вычисление.'),
            t('Lines with `←` can fail. Lines with `:=` cannot.', 'Строки с `←` могут завершиться ошибкой, строки с `:=` — нет.'),
            item('`let result ← look i`', 0, t('The call may return an error.', 'Вызов может вернуть ошибку.')),
            item('`let floor := i + 1`', 1, t('This is an ordinary definition.', 'Это обычное определение.')),
            item('`let (a, b) ← action`', 0, t('It runs `action` and takes the resulting pair apart.', 'Выполняет `action` и разбирает полученную пару.')),
            item('`let call := look i`', 1, t('This names the whole `Except` value. Nothing is taken out of it.', 'Имя получает всё значение `Except`. Из него ничего не извлекается.')), key='steps'))

term('option-bind', 'o.bind f', t('Continue if present', 'Продолжить, если есть'),
     t('For `o = some x` the result is `f x`. For `none` it is `none`. The function `f` itself returns an `Option`.',
       'Для `o = some x` результат — `f x`, для `none` — `none`. Сама функция `f` тоже возвращает `Option`.'),
     '#eval (some [6, 9]).bind List.head?', t('The list is present and has a first element: `some 6`.', 'Список есть, и у него есть первый элемент: `some 6`.'))
lesson('chained-option', t('Two steps, each may find nothing', 'Два шага, каждый может ничего не найти'), 'option-bind option short-fun',
       t('The same idea works for `Option`. In `o.bind f`, the function runs only if `o` holds a value. If either step finds nothing, the result is `none`.\n\n`lastFirst` takes a list of lists. `getLast?` looks for the last inner list, and `head?` looks for its first element. When you read such a chain, list every step that can end in `none`. The final `none` does not tell you which step it was.',
         'Для `Option` действует та же идея. В `o.bind f` функция выполняется, только если в `o` есть значение. Если хотя бы один шаг ничего не нашёл, результат — `none`.\n\n`lastFirst` принимает список списков. `getLast?` ищет последний внутренний список, а `head?` — его первый элемент. Читая такую цепочку, перечислите все шаги, которые могут закончиться `none`. По итоговому `none` нельзя понять, какой это был шаг.'),
       '''def lastFirst (xss : List (List Nat)) : Option Nat :=
  xss.getLast?.bind (·.head?)

#eval lastFirst [[1], [2, 3]]
#eval lastFirst [[1], []]''',
       read(t('What does the first `#eval` print?', 'Что выведет первая команда `#eval`?'),
            t('Take the last inner list first.', 'Сначала возьмите последний внутренний список.'),
            t('Then take the first element of `[2, 3]`.', 'Затем возьмите первый элемент `[2, 3]`.'),
            option('some 2', t('Both steps find something.', 'Оба шага что-то нашли.')),
            option('some 3', t('Three is the last element of the last list.', 'Три — последний элемент последнего списка.')),
            option('some 1', t('One is in the first inner list.', 'Единица стоит в первом внутреннем списке.'))),
       read(t('`lastFirst xss` is `none`. Which reasons are possible?', '`lastFirst xss` равно `none`. Какие причины возможны?'),
            t('Check both optional steps.', 'Проверьте оба шага, которые могут ничего не найти.'),
            t('Try `[]` and `[[1], []]`.', 'Попробуйте `[]` и `[[1], []]`.'),
            option(t('`xss` is empty, or its last list is empty.', '`xss` пуст, или пуст его последний список.'), t('Each of the two steps can end the chain.', 'Прервать цепочку может каждый из двух шагов.')),
            option(t('Only that `xss` is empty', 'Только то, что `xss` пуст'), t('For `[[1], []]` the outer list is not empty.', 'У `[[1], []]` внешний список не пуст.')),
            option(t('All inner lists are empty.', 'Все внутренние списки пусты.'), t('Only the last one matters.', 'Важен только последний.')), key='reasons'))

lesson('answer-contract', t('A claim with a match inside', 'Утверждение с match внутри'), 'match index exists except',
       t('A `match` can also stand inside a claim. Then it selects a claim. `Accurate look xs` says that `look` answers correctly about the list `xs`.\n\nRead it for a fixed `i`. There is an answer, the call succeeds with it, and the answer fits the list. If it is `none`, position `i` must lie past the end. If it is `some n`, position `i` must hold `n`.\n\nThe word `∃` stands before the equation `look i = .ok answer`, so an error violates this contract.',
         '`match` может стоять и внутри утверждения. Тогда он выбирает утверждение. `Accurate look xs` означает, что `look` правильно отвечает о списке `xs`.\n\nПрочитайте его для фиксированного `i`. Есть ответ, вызов успешно его возвращает, и ответ согласован со списком. Если это `none`, позиция `i` должна быть за концом списка. Если это `some n`, на позиции `i` должно стоять `n`.\n\nЗнак `∃` стоит перед равенством `look i = .ok answer`, поэтому ошибка нарушает этот контракт.'),
       '''def Accurate (look : Lookup) (xs : List Nat) : Prop :=
  ∀ i, ∃ answer, look i = .ok answer ∧
    match answer with
    | none => xs.length ≤ i
    | some n => xs[i]? = some n''',
       sort(t('Let `xs = [7]`. Which answers does the contract allow?', 'Пусть `xs = [7]`. Какие ответы допускает контракт?'),
            [t('Fits the contract', 'Подходит'), t('Violates it', 'Нарушает')],
            t('The list has only position zero.', 'В списке есть только позиция ноль.'),
            t('Replace `i` and `answer`, then read the matching line.', 'Подставьте `i` и `answer`, затем прочитайте подходящую строку.'),
            t('At zero only `.ok (some 7)` fits, at one only `.ok none`.', 'Для нуля подходит только `.ok (some 7)`, для единицы — только `.ok none`.'),
            item('`look 0 = .ok (some 7)`', 0, t('Position zero holds seven.', 'На позиции ноль стоит семь.')),
            item('`look 0 = .ok none`', 1, t('This would need `1 ≤ 0`.', 'Для этого нужно `1 ≤ 0`.')),
            item('`look 1 = .ok none`', 0, t('Here `1 ≤ 1` holds.', 'Здесь `1 ≤ 1` верно.')),
            item('`look 1 = .error "offline"`', 1, t('The contract demands a successful answer for every `i`.', 'Контракт требует успешного ответа для каждого `i`.'))),
       read(t('You receive `h : Accurate look xs`. Who had to exclude network failures?', 'Дано `h : Accurate look xs`. Кто должен был исключить сетевые сбои?'),
            t('`h` is evidence supplied to the theorem.', '`h` — доказательство, которое передают теореме.'),
            t('The theorem uses the contract. It does not establish it.', 'Теорема использует контракт, но не доказывает его.'),
            option(t('Whoever supplies `h`', 'Тот, кто передаёт `h`'), t('A real lookup that sometimes fails cannot meet this contract.', 'Реальный поиск, который иногда даёт сбой, этому контракту не соответствует.')),
            option(t('The theorem that takes `h`', 'Теорема, которая принимает `h`'), t('For the theorem `h` is an assumption.', 'Для теоремы `h` — предположение.')),
            option(t('The type `Lookup`', 'Тип `Lookup`'), t('The type explicitly allows errors.', 'Этот тип прямо допускает ошибки.')), key='supplier'))

lesson('partial-promise', t('“If it succeeds” is not “it succeeds”', '«Если удастся» — не то же, что «удастся»'), 'except implies exists',
       t('Two contracts for the same call can sound alike. `WhenOk` puts success in the premise: if a number comes back, it satisfies `P`. It never promises an answer. A lookup that always fails satisfies it.\n\n`AlwaysOk` puts success in the conclusion, but says nothing about the content. The answer may always be `none`.\n\nFor every contract, look on which side of the arrow the equation with `.ok` stands.',
         'Два контракта для одного вызова могут звучать похоже. В `WhenOk` успех стоит в посылке: если вернулось число, оно удовлетворяет `P`. Сам ответ не обещан. Поиск, который всегда завершается ошибкой, подходит под этот контракт.\n\nВ `AlwaysOk` успех стоит в заключении, но о содержании ничего не сказано. Ответом всегда может быть `none`.\n\nВ каждом контракте смотрите, по какую сторону стрелки стоит равенство с `.ok`.'),
       '''def WhenOk (look : Lookup) (P : Nat → Prop) : Prop :=
  ∀ i n, look i = .ok (some n) → P n

def AlwaysOk (look : Lookup) : Prop :=
  ∀ i, ∃ answer, look i = .ok answer''',
       sort(t('Let `P n` mean `5 < n`. Which contracts does each lookup satisfy?', 'Пусть `P n` означает `5 < n`. Каким контрактам соответствует каждый поиск?'),
            [t('Both', 'Обоим'), t('Only `WhenOk`', 'Только `WhenOk`'), t('Only `AlwaysOk`', 'Только `AlwaysOk`')],
            t('Ask first whether the lookup ever fails.', 'Сначала выясните, бывает ли сбой.'),
            t('Then check the returned numbers against `5 < n`.', 'Затем проверьте возвращаемые числа: `5 < n`.'),
            t('Constant errors violate only `AlwaysOk`. The answer three violates only `WhenOk`.', 'Постоянная ошибка нарушает только `AlwaysOk`, ответ «три» — только `WhenOk`.'),
            item('`fun _ => .error "off"`', 1, t('No number ever comes back, so `WhenOk` is never tested.', 'Числа никогда не возвращаются, поэтому `WhenOk` не на чем проверить.')),
            item('`fun _ => .ok none`', 0, t('It always succeeds and never returns a number.', 'Вызов всегда успешен, но число не возвращается никогда.')),
            item('`fun _ => .ok (some 8)`', 0, t('It always succeeds, and eight is above five.', 'Вызов всегда успешен, и восемь больше пяти.')),
            item('`fun _ => .ok (some 3)`', 2, t('It succeeds, but three is not above five.', 'Вызов успешен, но три не больше пяти.'))),
       choose(t('Which contract promises every request a suitable number, possibly a different one each time?', 'Какой контракт обещает на каждый запрос подходящее число, причём для разных запросов числа могут отличаться?'),
              t('Success, presence and `P` must all be promised.', 'Обещать нужно и успех, и наличие значения, и `P`.'),
              t('Put all three after `∃`.', 'Поместите все три требования после `∃`.'),
              option('∀ i, ∃ n, look i = .ok (some n) ∧ P n', t('Each request succeeds with a number that satisfies `P`.', 'Каждый запрос успешно возвращает число, удовлетворяющее `P`.')),
              option('∀ i n, look i = .ok (some n) → P n', t('Success is only a premise here.', 'Здесь успех — лишь посылка.')),
              option('∃ n, P n ∧ ∀ i, look i = .ok (some n)', t('This demands the same number for all requests.', 'Здесь на все запросы требуется одно и то же число.'))))

lesson('accepted', t('Success can mean “no”', 'Успешный ответ может означать «нет»'), 'except iff bool',
       t('Many checks return `Except String Bool`. Then there are again three answers. `.ok true` accepts, `.ok false` rejects, and `.error` could not decide. The call was successful in the first two cases.\n\n`Decides test P` links a successful answer to a property. It gives both directions: `true` means that `P n` holds, `false` means that it does not. About an error it says nothing.',
         'Многие проверки возвращают `Except String Bool`. Тогда ответов снова три. `.ok true` — принято, `.ok false` — отклонено, `.error` — решить не удалось. В первых двух случаях вызов прошёл успешно.\n\n`Decides test P` связывает успешный ответ со свойством, причём в обе стороны: `true` означает, что `P n` верно, а `false` — что неверно. Об ошибке ничего не сказано.'),
       '''def Decides (test : Nat → Except String Bool)
    (P : Nat → Prop) : Prop :=
  ∀ n b, test n = .ok b → (b = true ↔ P n)''',
       sort(t('Given `Decides test P`, what follows from each answer?', 'Дано `Decides test P`. Что следует из каждого ответа?'),
            ['`P 4`', '`¬ P 4`', t('Neither', 'Ни то ни другое')],
            t('Replace `b` by the returned value.', 'Подставьте вместо `b` возвращённое значение.'),
            t('For `false`, the claim `false = true` is wrong, so `P 4` must be wrong too.', 'Для `false` утверждение `false = true` ложно, значит, ложно и `P 4`.'),
            t('Only an answer with `.ok` triggers the contract.', 'Контракт действует только для ответа с `.ok`.'),
            item('`test 4 = .ok true`', 0, t('The left side of `↔` holds.', 'Левая часть `↔` верна.')),
            item('`test 4 = .ok false`', 1, t('The left side of `↔` fails, so the right side fails too.', 'Левая часть `↔` ложна, поэтому ложна и правая.')),
            item('`test 4 = .error "busy"`', 2, t('The premise of the contract is not met.', 'Посылка контракта не выполнена.'))),
       read(t('A report says: “The signature check completed successfully.” What must you still ask?', 'В отчёте сказано: «Проверка подписи успешно завершена». Что ещё нужно уточнить?'),
            t('Success describes the call.', 'Успех относится к вызову.'),
            t('Which Boolean was inside `.ok`?', 'Какое логическое значение было внутри `.ok`?'),
            option(t('Whether the answer was `true`', 'Был ли ответ `true`'), t('A successful check may reject the signature.', 'Успешно выполненная проверка могла отклонить подпись.')),
            option(t('Nothing, the signature is valid', 'Ничего: подпись верна'), t('`.ok false` is also a completed check.', '`.ok false` — тоже завершённая проверка.')),
            option(t('Whether the call returned an error', 'Не вернул ли вызов ошибку'), t('“Successfully” already excludes that.', 'Слово «успешно» это уже исключает.')), key='report'))

chapter('numbers', t('Numbers in a machine', 'Числа в машине'),
        t('Find out which arithmetic is meant. Watch for bounds, wraparound, conversions and rounding.',
          'Выясняем, какая арифметика имеется в виду. Следим за границами, переполнением, преобразованиями и округлением.'), 'types')

term('uint8', 'UInt8', t('Byte', 'Байт'),
     t('Unsigned numbers from zero to 255. Its operations wrap around: after 255 comes zero.', 'Беззнаковые числа от нуля до 255. Операции выполняются по кругу: после 255 идёт ноль.'),
     '#eval (255 : UInt8) + 1', t('The result is `0`.', 'Получаем `0`.'))
term('to-nat', 'x.toNat', t('Value as a natural number', 'Значение как натуральное число'),
     t('Turns a machine number into a `Nat`. Arithmetic after the conversion has no upper bound.', 'Превращает машинное число в `Nat`. После преобразования арифметика не ограничена сверху.'),
     '#eval (200 : UInt8).toNat + 100', t('The sum `300` does not fit into a byte, but it is a `Nat`.', 'Сумма `300` не помещается в байт, но здесь это `Nat`.'))
lesson('byte-value', t('Add first or convert first?', 'Сначала сложить или сначала преобразовать?'), 'uint8 to-nat nat',
       t('A `UInt8` holds a number from 0 to 255. Its addition wraps around: only the remainder modulo 256 is kept, and no error is reported.\n\nSo it matters where the conversion `toNat` stands. In the first line the byte becomes a natural number before the addition. In the second line the bytes are added first. The code looks almost the same, but the results are different.\n\nSimilar types with 16, 32 and 64 bits follow the same rule.',
         '`UInt8` хранит число от 0 до 255. Сложение идёт по кругу: остаётся только остаток от деления на 256, и об ошибке не сообщается.\n\nПоэтому важно, где стоит преобразование `toNat`. В первой строке байт становится натуральным числом ещё до сложения. Во второй сначала складываются байты. Запись почти одинаковая, а результаты разные.\n\nПохожие типы на 16, 32 и 64 бита подчиняются тому же правилу.'),
       '''#eval (250 : UInt8).toNat + 10
#eval ((250 : UInt8) + 10).toNat''',
       read(t('What does the second line print?', 'Что выведет вторая строка?'),
            t('The addition happens in bytes.', 'Складываются байты.'),
            t('Subtract 256 from 260.', 'Вычтите 256 из 260.'),
            option('4', t('After 255 the count starts again at zero.', 'После 255 счёт начинается снова с нуля.')),
            option('260', t('The first line prints this. There the addition uses `Nat`.', 'Это выведет первая строка: там складываются числа `Nat`.')),
            option('255', t('The result does not stop at the maximum.', 'Результат не останавливается на максимуме.'))),
       read(t('A contract guarantees `(a + b).toNat ≤ 255` for bytes `a` and `b`. Is the addition free of overflow?', 'Контракт гарантирует `(a + b).toNat ≤ 255` для байтов `a` и `b`. Исключено ли переполнение?'),
            t('Test the claim with 250 and 10.', 'Проверьте утверждение на 250 и 10.'),
            t('Every byte is at most 255.', 'Любой байт не больше 255.'),
            option(t('No, this always holds.', 'Нет, это верно всегда.'), t('Even a wrapped sum is a byte. The useful bound is `a.toNat + b.toNat ≤ 255`.', 'Байтом остаётся и переполнившаяся сумма. Полезная граница — `a.toNat + b.toNat ≤ 255`.')),
            option(t('Yes, the sum fits.', 'Да, сумма помещается.'), t('The bound is checked after the wraparound.', 'Граница проверяется уже после переполнения.')),
            option(t('Yes, Lean would report an error.', 'Да, Lean сообщил бы об ошибке.'), t('`UInt8` wraps around without an error.', '`UInt8` переполняется без сообщения об ошибке.')), key='empty-bound'),
       choose(t('The byte `n` is increased by one. Which condition rules out wraparound?', 'Байт `n` увеличивают на единицу. Какое условие исключает переполнение?'),
              t('Only one value of `n` is dangerous.', 'Опасно только одно значение `n`.'),
              t('If something is greater than `n`, then `n` is not the maximum.', 'Если что-то больше `n`, то `n` — не максимум.'),
              option('(limit : UInt8) (h : n < limit)', t('`limit` is at most 255, so `n` is at most 254.', '`limit` не больше 255, поэтому `n` не больше 254.')),
              option('(limit : UInt8) (h : n ≤ limit)', t('With `limit = 255` this allows `n = 255`.', 'При `limit = 255` допускается `n = 255`.')),
              option('(h : 0 ≤ n)', t('This holds for every byte.', 'Это верно для любого байта.'))))

lesson('checked-add', t('An addition that can refuse', 'Сложение, которое может отказать'), 'named-if except structure to-nat',
       t('Another convention reports an overflow. Here a byte is a number with a proof of its bound. `addChecked` returns the sum if it fits and an error otherwise.\n\nCompare two expressions. `x.val + y.val` is a sum of natural numbers and always exists. `addChecked x y` is a computation that may fail. The condition in the code connects them: there is a result only if the sum fits.\n\nThe bound includes 255. A strict comparison would exclude the largest byte.',
         'По другому соглашению о переполнении сообщается. Здесь байт — это число с доказательством его границы. `addChecked` возвращает сумму, если она помещается, иначе ошибку.\n\nСравните два выражения. `x.val + y.val` — сумма натуральных чисел, она есть всегда. `addChecked x y` — вычисление, которое может не удаться. Их связывает условие в коде: результат есть, только если сумма помещается.\n\nГраница включает 255. Строгое сравнение исключило бы наибольший байт.'),
       '''structure U8 where
  val : Nat
  small : val ≤ 255

def addChecked (x y : U8) : Except String U8 :=
  if h : x.val + y.val ≤ 255 then
    .ok ⟨x.val + y.val, h⟩
  else .error "overflow"''',
       read(t('You know `x.val + y.val = 300`. What does `addChecked x y` return?', 'Известно, что `x.val + y.val = 300`. Что вернёт `addChecked x y`?'),
            t('Check the condition of the `if`.', 'Проверьте условие `if`.'),
            t('300 is not at most 255.', '300 больше 255.'),
            option(t('An error', 'Ошибку'), t('The sum exists as a natural number but not as a byte.', 'Как натуральное число сумма есть, а как байт — нет.')),
            option(t('The byte 44', 'Байт 44'), t('That is what wrapping `UInt8` addition would give.', 'Так сработало бы сложение `UInt8` по кругу.')),
            option(t('The byte 300', 'Байт 300'), t('No `U8` can hold it, because the proof `small` would be missing.', 'Такого `U8` нет: не нашлось бы доказательства `small`.'))),
       choose(t('Which additional input guarantees success for `x` and `y`?', 'Какой дополнительный аргумент гарантирует успех для `x` и `y`?'),
              t('Success needs the condition of the first branch.', 'Для успеха нужно условие первой ветви.'),
              t('Include the largest byte.', 'Не исключайте наибольший байт.'),
              option('(h : x.val + y.val ≤ 255)', t('With this evidence the first branch is chosen.', 'С этим доказательством выбирается первая ветвь.')),
              option('(h : x.val ≤ 255 ∧ y.val ≤ 255)', t('Both values already satisfy this. The sum may still be too large.', 'Это и так верно для обоих. Сумма всё равно может не поместиться.')),
              option('(h : ∃ n, n = x.val + y.val)', t('A natural sum always exists.', 'Натуральная сумма существует всегда.'))),
       sort(t('What can each expression do for a pair of bytes?', 'Что может произойти с каждым выражением для пары байтов?'),
            [t('Always gives a number', 'Всегда даёт число'), t('May give an error', 'Может дать ошибку'), t('Is a claim', 'Это утверждение')],
            t('Find the type of each expression.', 'Определите тип каждого выражения.'),
            t('Only the call of `addChecked` has type `Except String U8`.', 'Тип `Except String U8` только у вызова `addChecked`.'),
            t('A sum of `val` fields is a `Nat`. A comparison is a `Prop`.', 'Сумма полей `val` имеет тип `Nat`, сравнение — тип `Prop`.'),
            item('`x.val + y.val`', 0, t('This is unbounded addition in `Nat`.', 'Это неограниченное сложение в `Nat`.')),
            item('`addChecked x y`', 1, t('This is the modelled machine operation.', 'Это модель машинной операции.')),
            item('`x.val + y.val ≤ 255`', 2, t('It may be true or false for the given bytes.', 'Для данных байтов оно может быть верным или ложным.')), key='kinds'))

term('coercion', '↑n', t('Inserted conversion', 'Вставленное преобразование'),
     t('The arrow in Lean’s output marks a conversion to another type, for example from `Nat` to `Int`. The mathematical signs `ℕ` and `ℤ` name the same two types.',
       'Стрелка в ответе Lean отмечает преобразование в другой тип, например из `Nat` в `Int`. Математические знаки `ℕ` и `ℤ` обозначают те же два типа.'),
     '#check fun (n : Nat) => (n : Int)', t('Lean displays the result as `↑n`.', 'Lean показывает результат как `↑n`.'))
term('bitvec', '200#8', t('Bits of fixed width', 'Биты фиксированной ширины'),
     t('`200#8` has type `BitVec 8`: eight bits. The bits have no sign of their own. `toNat` and `toInt` read them in different ways.',
       '`200#8` имеет тип `BitVec 8` — это восемь битов. Сами по себе биты не имеют знака. `toNat` и `toInt` читают их по-разному.'),
     '#eval (255#8).toInt', t('Read with a sign, eight ones mean `-1`.', 'Со знаком восемь единиц означают `-1`.'))
lesson('conversions', t('The same bits, another number', 'Те же биты, другое число'), 'coercion bitvec to-nat int',
       t('When a claim mixes number types, find every conversion. In the first line Lean adds a `Nat` and an `Int`. It converts the first and prints `↑n + z`.\n\nThe bits `200#8` can be read as the unsigned number 200 or, with a sign, as -56. `BitVec.ofNat 8` keeps only the lowest eight bits of a number, so 258 becomes two.\n\n`Bool.toNat` turns `true` into one and `false` into zero. That is how a test enters a sum.',
         'Если в утверждении смешаны числовые типы, найдите каждое преобразование. В первой строке Lean складывает `Nat` и `Int`. Первое число он преобразует и выводит `↑n + z`.\n\nБиты `200#8` можно прочитать как беззнаковое число 200 или как число со знаком -56. `BitVec.ofNat 8` оставляет только восемь младших битов, поэтому 258 превращается в два.\n\n`Bool.toNat` превращает `true` в единицу, а `false` — в ноль. Так результат проверки попадает в сумму.'),
       '''#check fun (n : Nat) (z : Int) => n + z
#eval (200#8).toNat
#eval (200#8).toInt
#eval (BitVec.ofNat 8 258).toNat
#eval true.toNat + false.toNat''',
       sort(t('Which number results?', 'Какое число получится?'),
            ['`200`', '`-56`', '`2`'],
            t('Ask which bits are stored and how they are read.', 'Выясните, какие биты хранятся и как их читают.'),
            t('To read the sign, subtract 256 if the value is at least 128. To cut to eight bits, take the remainder modulo 256.', 'Чтобы учесть знак, вычтите 256, если значение не меньше 128. Чтобы оставить восемь битов, возьмите остаток от деления на 256.'),
            t('258 leaves the remainder two, and 456 leaves 200.', '258 даёт остаток два, а 456 — остаток 200.'),
            item('`(200#8).toNat`', 0, t('The bits are read without a sign.', 'Биты читаются без знака.')),
            item('`(200#8).toInt`', 1, t('The same bits are read with a sign.', 'Те же биты читаются со знаком.')),
            item('`(BitVec.ofNat 8 258).toNat`', 2, t('The higher bits were cut off.', 'Старшие биты отброшены.')),
            item('`(BitVec.ofNat 8 456).toNat`', 0, t('456 and 200 have the same lowest eight bits.', 'У 456 и 200 одинаковые восемь младших битов.'))),
       read(t('Lean prints a claim with `↑count ≤ balance`. What do you look up?', 'Lean показывает утверждение с `↑count ≤ balance`. Что нужно проверить?'),
            t('The arrow hides a function.', 'За стрелкой скрывается функция.'),
            t('You need the types of both sides.', 'Нужны типы обеих сторон.'),
            option(t('The types of `count` and `balance`', 'Типы `count` и `balance`'), t('They tell you which conversion was inserted and in which number system the comparison happens.', 'По ним видно, какое преобразование вставлено и в какой системе чисел идёт сравнение.')),
            option(t('Whether `count` was increased', 'Увеличили ли `count`'), t('The arrow marks a change of type, not an increase.', 'Стрелка означает смену типа, а не увеличение.')),
            option(t('Nothing, the arrow can be ignored', 'Ничего: стрелку можно не замечать'), t('Some conversions cut off bits. Find out which one it is.', 'Некоторые преобразования отбрасывают биты. Выясните, какое именно здесь.')), key='arrow'))

term('division', 'a / b', t('Division of natural numbers', 'Деление натуральных чисел'),
     t('In `Nat`, `/` drops the remainder and `%` gives it. Division by zero returns zero.', 'В `Nat` знак `/` отбрасывает остаток, а `%` его возвращает. При делении на ноль получается ноль.'),
     '#eval (7 / 3, 7 % 3)', t('Three fits twice, with remainder one: `(2, 1)`.', 'Тройка помещается дважды, остаток один: `(2, 1)`.'))
lesson('arithmetic', t('Read the formula, not your expectation', 'Читаем формулу, а не свои ожидания'), 'division nat',
       t('Three rules explain most surprises in `Nat`. Addition and subtraction are worked out from left to right. Subtraction stops at zero. Division drops the remainder, which `%` returns. The power `2 ^ 3` means two cubed, that is, eight.\n\n`(n + size - 1) / size` is a common way to round up. It gives the number of pages needed for `n` lines. This only makes sense if `size` is not zero.\n\nAlso look for `min` and `max`. The bound `min a b ≤ n` is already met when `n` reaches the smaller of the two.',
         'Большинство неожиданностей в `Nat` объясняют три правила. Сложение и вычитание выполняются слева направо. Вычитание останавливается на нуле. Деление отбрасывает остаток, а `%` его возвращает. Степень `2 ^ 3` — это два в кубе, то есть восемь.\n\n`(n + size - 1) / size` — распространённый способ округлить вверх. Так получают число страниц для `n` строк. Это имеет смысл, только если `size` не равен нулю.\n\nОбращайте внимание и на `min` с `max`. Граница `min a b ≤ n` выполнена уже тогда, когда `n` достигает меньшего из двух чисел.'),
       '''#eval 2 + 1 - 5 + 4
#eval (7 / 3, 7 % 3, 2 ^ 3)

def pages (n size : Nat) : Nat :=
  (n + size - 1) / size

#eval pages 10 4
#eval pages 8 4''',
       read(t('What does the first line print?', 'Что выведет первая строка?'),
            t('Work from left to right in `Nat`.', 'Считайте слева направо в `Nat`.'),
            t('Three minus five is zero here.', 'Три минус пять здесь равно нулю.'),
            option('4', t('After the subtraction stops at zero, four is added.', 'Вычитание остановилось на нуле, затем прибавляется четыре.')),
            option('2', t('This would be the result with `Int`.', 'Такой результат получился бы в `Int`.')),
            option('0', t('The four is still added after the subtraction.', 'После вычитания ещё прибавляется четыре.'))),
       fill(t('How many pages do nine lines need if a page holds four?', 'Сколько страниц нужно для девяти строк, если на странице помещается четыре?'), 'pages 9 4 = ___', '3',
            t('Two pages hold only eight lines.', 'На двух страницах помещается только восемь строк.'),
            t('Compute `12 / 4`.', 'Вычислите `12 / 4`.'),
            t('The third page holds a single line. The formula rounds up.', 'На третьей странице одна строка. Формула округляет вверх.'), ('2', '3', '4')),
       read(t('A contract promises `min needed 100 ≤ sent`. Exactly 100 parts were sent, but 500 are needed. Is it violated?', 'Контракт обещает `min needed 100 ≤ sent`. Отправлено ровно 100 частей, а нужно 500. Нарушен ли контракт?'),
            t('Compute the minimum first.', 'Сначала вычислите минимум.'),
            t('`min 500 100` is 100.', '`min 500 100` равно 100.'),
            option(t('No', 'Нет'), t('The smaller number is enough. The contract does not promise all needed parts.', 'Достаточно меньшего числа. Всех нужных частей контракт не обещает.')),
            option(t('Yes, 400 parts are missing', 'Да, не хватает 400 частей'), t('They are missing, but the contract did not promise them.', 'Их действительно нет, но контракт их и не обещал.')),
            option(t('It cannot be decided', 'Определить нельзя'), t('Both numbers are known: 100 is at most 100.', 'Оба числа известны: 100 не больше 100.')), key='minimum'))

lesson('imported-scalars', t('Numbers from a Rust model', 'Числа из модели Rust'), 'uint8 bitvec coercion import',
       t('Specifications of Rust programs often use other libraries. The next excerpts use Aeneas and the `CoreModels` of hax, which the first lines load. Lean checked them, but not in the file of this course.\n\n`7#u8` is an unsigned byte and `(2#i32)` a signed number with 32 bits. `usize` depends on the platform. `0x2a` is hexadecimal for 42. `.val` gives the mathematical value: a `ℕ` for unsigned types and a `ℤ` for signed ones. In its output Lean prints `.val` as `↑`. `.bv` gives the bits.\n\nDo not guess such spellings. Ask `#check` for the type of every part.',
         'В спецификациях программ на Rust часто используют другие библиотеки. Следующие отрывки используют Aeneas и `CoreModels` из hax — их загружают первые строки. Lean проверил отрывки, но не в файле этого курса.\n\n`7#u8` — беззнаковый байт, `(2#i32)` — число со знаком на 32 бита. Размер `usize` зависит от платформы. `0x2a` — шестнадцатеричная запись 42. `.val` даёт математическое значение: `ℕ` для беззнаковых типов и `ℤ` для типов со знаком. В ответах Lean вместо `.val` стоит `↑`. `.bv` даёт биты.\n\nНе угадывайте смысл таких обозначений. Спрашивайте у `#check` тип каждой части.'),
       '''import Aeneas
import CoreModels
open Aeneas.Std

#check (7#u8).val
#check (0x2a#u32).val
#check (2#i32).val
#check (4#u64).val + (2#i32).val
#check (200#u8).bv''',
       sort(t('Which type does each value have?', 'Какой тип у каждого значения?'),
            ['`ℕ`', '`ℤ`', '`BitVec 8`'],
            t('The letter `u` means unsigned, `i` means signed.', 'Буква `u` означает «без знака», `i` — «со знаком».'),
            t('If one summand is an integer, Lean converts the other one.', 'Если одно слагаемое целое, Lean преобразует и другое.'),
            t('Unsigned values give `ℕ`. As soon as a signed value takes part, the result is `ℤ`.', 'Беззнаковые значения дают `ℕ`. Если участвует число со знаком, результат — `ℤ`.'),
            item('`(7#u8).val`', 0, t('An unsigned byte has a natural value.', 'Значение беззнакового байта — натуральное число.')),
            item('`(2#i32).val`', 1, t('A signed value can be negative.', 'Число со знаком может быть отрицательным.')),
            item('`(4#u64).val + (2#i32).val`', 1, t('Lean also converts the first summand to `ℤ` and marks this with a second `↑`.', 'Lean переводит в `ℤ` и первое слагаемое и отмечает это второй стрелкой `↑`.')),
            item('`(200#u8).bv`', 2, t('These are the bits, not a number. Lean prints the width as `UScalarTy.U8.numBits`, which is eight.', 'Это биты, а не число. Ширину Lean показывает как `UScalarTy.U8.numBits`, то есть восемь.'))),
       read(t('Let `x` be a signed byte. When is only one of the claims `x.bv.toNat < 100` and `x.val < 100` true?', 'Пусть `x` — байт со знаком. Когда из утверждений `x.bv.toNat < 100` и `x.val < 100` верно только одно?'),
            t('Read the bits of a negative number without a sign.', 'Прочитайте биты отрицательного числа без знака.'),
            t('For minus one, all eight bits are set.', 'У минус единицы установлены все восемь битов.'),
            option(t('When `x` is negative', 'Когда `x` отрицателен'), t('For minus one, `x.val` is -1, but `x.bv.toNat` is 255. Only the second claim holds.', 'Для минус единицы `x.val` равно -1, а `x.bv.toNat` равно 255. Верно только второе утверждение.')),
            option(t('Never', 'Никогда'), t('The bits are the same, but they are read in two ways.', 'Биты одни и те же, но читаются по-разному.')),
            option(t('When `x` is greater than 100', 'Когда `x` больше 100'), t('For zero and positive values both readings agree.', 'Для нуля и положительных значений оба прочтения совпадают.')), key='signed-bits'),
       external=True)

term('rustm', 'RustM A', t('Computation of a Rust program', 'Вычисление программы на Rust'),
     t('In the Aeneas model used here, such a computation returns successfully with `ok a`, fails, or does not terminate.',
       'В используемой здесь модели Aeneas такое вычисление либо успешно возвращает `ok a`, либо завершается сбоем, либо не завершается.'),
     'inductive Run (α : Type) where\n  | ok (a : α)\n  | fail (message : String)\n  | div', t('This is a simplified picture. `div` stands for a computation that never ends.', 'Это упрощённая схема. `div` обозначает вычисление, которое никогда не заканчивается.'))
lesson('imported-results', t('An operation or its mathematical value?', 'Операция или её математическое значение?'), 'rustm except to-nat',
       t('In these libraries `x + y` for two `U32` values is not a number. It is a checked computation of type `RustM U32`, which can fail. The sum `x.val + y.val` is an ordinary natural number.\n\nSuch a computation returns `ok` with a value, fails, or never ends. The table shows more notation from the same libraries.',
         'В этих библиотеках `x + y` для двух значений `U32` — не число, а вычисление с проверкой, имеющее тип `RustM U32`. Оно может завершиться сбоем. А сумма `x.val + y.val` — обычное натуральное число.\n\nТакое вычисление возвращает `ok` со значением, завершается сбоем или не завершается никогда. В таблице — другие обозначения из тех же библиотек.'),
       '''#check fun (x y : U32) => (x + y : RustM U32)
#check fun (x y : U32) => x.val + y.val
#check fun (a : Array U8 6#usize) => a.val''',
       sort(t('Each line is an equality. What does it speak about?', 'Каждая строка — равенство. О чём оно говорит?'),
            [t('A computation that may fail', 'О вычислении с возможным сбоем'), t('A mathematical value', 'О математическом значении')],
            t('Look for `.val`.', 'Ищите `.val`.'),
            t('`x + y = ok z` also says that the addition succeeded.', '`x + y = ok z` говорит и о том, что сложение удалось.'),
            t('Only the expressions with `.val` on every part leave the machine behind.', 'К обычной математике относятся только выражения, где каждая часть взята через `.val`.'),
            item('`x + y = ok z`', 0, t('This includes the claim that no overflow occurred.', 'Отсюда следует и то, что переполнения не было.')),
            item('`x.val + y.val = 300`', 1, t('This is a fact about natural numbers.', 'Это факт о натуральных числах.')),
            item('`a.val.length = 6`', 1, t('For this array type it always holds.', 'Для этого типа массива это верно всегда.'))),
       read(t('A contract says only `x.val + y.val = 5000000000`. What follows for `x + y` in `U32`?', 'Контракт сообщает только `x.val + y.val = 5000000000`. Что следует для `x + y` в `U32`?'),
            t('The largest `U32` is 4294967295.', 'Наибольшее значение `U32` — 4294967295.'),
            t('The mathematical sum does not fit.', 'Математическая сумма не помещается.'),
            option(t('The operation fails.', 'Операция завершится сбоем.'), t('The sum is larger than `U32.max`, so the checked addition fails. Had the contract said 300, the sum would fit.', 'Сумма больше `U32.max`, поэтому сложение с проверкой завершится сбоем. Будь в контракте 300, сумма поместилась бы.')),
            option(t('It returns 5000000000.', 'Она вернёт 5000000000.'), t('No `U32` has this value.', 'Такого значения `U32` нет.')),
            option(t('It wraps around.', 'Счёт пойдёт по кругу.'), t('In this model `+` is checked. The type `UInt32` in Lean wraps around.', 'В этой модели `+` проверяет переполнение. По кругу считает тип `UInt32` в Lean.')), key='no-room'),
       read(t('It is proved that every round of a loop returns `ok (cont s)` or `ok (done r)`. Does the loop end?', 'Доказано, что каждый проход цикла возвращает `ok (cont s)` или `ok (done r)`. Завершится ли цикл?'),
            t('`ok` speaks about a single round.', '`ok` относится к одному проходу.'),
            t('What happens if every round asks for another one?', 'Что будет, если каждый проход запрашивает следующий?'),
            option(t('This does not follow.', 'Этого не следует.'), t('The rounds succeed, but `cont` may be returned forever. Look for a quantity that decreases.', 'Проходы успешны, но `cont` может возвращаться вечно. Ищите величину, которая убывает.')),
            option(t('Yes, because every round succeeds.', 'Да, потому что каждый проход успешен.'), t('A successful round may just ask for the next one.', 'Успешный проход может просто запросить следующий.')),
            option(t('No, it runs forever.', 'Нет, он будет работать вечно.'), t('It ends as soon as `done` is returned. We do not know whether that happens.', 'Он закончится, как только вернётся `done`. Произойдёт ли это, неизвестно.')), key='loop'),
       table=table([t('Notation', 'Запись'), t('Meaning', 'Значение')],
                   ['`U32.max`', t('The largest `U32`, 4294967295', 'Наибольшее значение `U32`: 4294967295')],
                   ['`Array U8 6#usize`', t('Exactly six bytes. `.val` is the list of them.', 'Ровно шесть байтов. `.val` — их список.')],
                   ['`Slice U8`', t('Bytes with `.val` as well, but the type does not fix how many', 'Тоже байты со списком `.val`, но их число в типе не указано')],
                   ['`ok .None`', t('Success, but without a value. hax writes `.Some` and `.None` for `some` and `none`.', 'Успех, но без значения. В hax вместо `some` и `none` пишут `.Some` и `.None`.')],
                   ['`ok (cont s)`', t('One round of a loop ended. Continue with the state `s`.', 'Проход цикла закончен. Дальше — с состоянием `s`.')],
                   ['`ok (done r)`', t('The loop ends with the result `r`.', 'Цикл завершается с результатом `r`.')]),
       external=True)

term('finset', 'Finset.range k', t('Finite set', 'Конечное множество'),
     t('In Mathlib, `Finset.range k` is the set of natural numbers below `k`, and `s.card` is the number of elements of `s`.',
       'В Mathlib `Finset.range k` — множество натуральных чисел меньше `k`, а `s.card` — число элементов `s`.'),
     '#eval (List.range 5).length', t('The matching list also has five elements.', 'В соответствующем списке тоже пять элементов.'))
lesson('finite-count', t('Counting without repetitions', 'Считаем без повторов'), 'finset count range reach',
       t('Mathlib contracts often count with finite sets. Read the first expression from the inside out: numbers below seven, then only the multiples of three, then how many there are. A set contains every element once. `List.countP` counts positions, so repeated values count repeatedly.\n\nThe second line uses `Relation.ReflTransGen` from the same library. With `refl` it proves that zero steps lead from zero to zero.\n\nBoth lines were checked with Mathlib, separately from the file of this course.',
         'В контрактах с Mathlib часто считают с помощью конечных множеств. Читайте первое выражение изнутри наружу: числа меньше семи, затем только кратные трём, затем их количество. Во множестве каждый элемент содержится один раз. А `List.countP` считает позиции, поэтому повторы учитываются каждый раз.\n\nВторая строка использует `Relation.ReflTransGen` из той же библиотеки. С помощью `refl` доказано, что из нуля в ноль ведут ноль шагов.\n\nОбе строки проверены с Mathlib отдельно от файла этого курса.'),
       '''#eval ((Finset.range 7).filter fun n => n % 3 = 0).card

example : Relation.ReflTransGen (Step 2) 0 0 := .refl''',
       read(t('What does the first line print?', 'Что выведет первая строка?'),
            t('List the numbers below seven that leave no remainder.', 'Выпишите числа меньше семи, которые делятся на три без остатка.'),
            t('Do not forget zero.', 'Не забудьте ноль.'),
            option('3', t('Zero, three and six remain.', 'Остаются ноль, три и шесть.')),
            option('2', t('Zero is a multiple of three as well.', 'Ноль тоже кратен трём.')),
            option('7', t('That is the number before filtering.', 'Столько чисел было до отбора.'))),
       read(t('A log contains the key five three times. How do a set and a list count it?', 'Ключ пять встречается в журнале три раза. Как его сосчитают множество и список?'),
            t('A set only records whether an element occurs.', 'Множество учитывает лишь то, есть ли элемент.'),
            t('`countP` looks at every position.', '`countP` проверяет каждую позицию.'),
            option(t('Set: once. List: three times.', 'Множество — один раз, список — три.'), t('Check whether a bound is meant for different keys or for all attempts.', 'Выясните, ограничивает ли контракт число разных ключей или число всех попыток.')),
            option(t('Both: once', 'Оба — один раз'), t('A list keeps repetitions.', 'Список сохраняет повторы.')),
            option(t('Both: three times', 'Оба — три раза'), t('A set has no repetitions.', 'Во множестве повторов нет.')), key='distinct'),
       read(t('In Mathlib, `ReflTransGen R a b` is given. How many steps lead from `a` to `b`?', 'Дано `ReflTransGen R a b` из Mathlib. Сколько шагов ведёт от `a` к `b`?'),
            t('Look at the last line of the excerpt.', 'Посмотрите на последнюю строку отрывка.'),
            t('`refl` uses no step at all.', '`refl` обходится совсем без шагов.'),
            option(t('Some finite number, possibly zero', 'Какое-то конечное число, возможно ноль'), t('Some chain of steps exists. Its length is not stated, and a chain without steps needs `a = b`.', 'Какая-то цепочка шагов существует. Её длина не указана, а цепочка без шагов возможна только при `a = b`.')),
            option(t('At least one', 'Хотя бы один'), t('That is expressed by the related `Relation.TransGen`.', 'Это выражает родственное отношение `Relation.TransGen`.')),
            option(t('Exactly one', 'Ровно один'), t('That would simply be `R a b`.', 'Это было бы просто `R a b`.')), key='zero-steps'),
       external=True)

chapter('trust', t('What is left to trust?', 'На что остаётся полагаться?'),
        t('Separate what Lean proved from what was assumed and from what lies outside the model.',
          'Отделяем доказанное в Lean от принятого как предположение и от того, что лежит за пределами модели.'), 'context')

lesson('abstract-function', t('A function without a description', 'Функция без описания'), 'opaque exists except',
       t('You have seen `opaque` with a body. It can also stand without one. Then `tint` is some fixed function. Lean knows only its type and that equal inputs give equal outputs. Hash functions and device calls are often modelled like this.\n\n`paint` wraps the result of the function in `.ok`. So the model says that painting never fails. This is a decision of whoever wrote the model. Lean cannot tell whether it matches the real device.',
         'Вы уже видели `opaque` с телом. Объявить функцию можно и без него. Тогда `tint` — какая-то фиксированная функция. Lean знает только её тип и то, что для равных аргументов результаты равны. Так часто моделируют хеш-функции и обращения к устройствам.\n\n`paint` оборачивает результат функции в `.ok`. Значит, в модели окраска всегда удаётся. Так решил автор модели. Соответствует ли это реальному устройству, Lean определить не может.'),
       '''opaque tint : Nat → Nat

def paint (n : Nat) : Except String Nat :=
  .ok (tint n)

theorem painted (n : Nat) : ∃ m, paint n = .ok m :=
  ⟨tint n, rfl⟩''',
       sort(t('What follows from these declarations?', 'Что следует из этих объявлений?'),
            [t('Follows', 'Следует'), t('Not known', 'Неизвестно')],
            t('Which facts need to know the values of `tint`?', 'Для каких фактов нужно знать значения `tint`?'),
            t('Only the type and the wrapper `paint` are visible.', 'Видны только тип и обёртка `paint`.'),
            t('Equal inputs give equal results, and `paint` always succeeds. Range and collisions are not described.', 'Для равных аргументов результаты равны, и `paint` всегда успешна. О границах и совпадениях ничего не сказано.'),
            item('`tint 4 = tint 4`', 0, t('A function returns the same value for the same input.', 'Для одного и того же аргумента функция даёт одно и то же значение.')),
            item('`∃ m, paint 4 = .ok m`', 0, t('This is `painted 4`.', 'Это `painted 4`.')),
            item('`tint 4 < 10`', 1, t('No declaration gives a bound.', 'Ни одно объявление не задаёт границу.')),
            item('`tint 4 ≠ tint 5`', 1, t('Different inputs may collide.', 'Для разных аргументов результат может совпасть.'))),
       read(t('The real painting machine sometimes jams. What does `painted` tell you about it?', 'Настоящая красильная машина иногда заедает. Что говорит о ней `painted`?'),
            t('The theorem speaks about the definition `paint`.', 'Теорема говорит об определении `paint`.'),
            t('Who claims that `paint` describes the machine?', 'Кто утверждает, что `paint` описывает машину?'),
            option(t('Nothing until the model fits the machine', 'Ничего, пока модель не соответствует машине'), t('The model has no failure. Someone has to justify or change it.', 'В модели сбоев нет. Это нужно обосновать или исправить.')),
            option(t('It will not jam again.', 'Она больше не заест.'), t('A theorem about a model does not repair a machine.', 'Теорема о модели не чинит машину.')),
            option(t('The theorem is wrong.', 'Теорема неверна.'), t('The theorem is right about `paint`. The question is what `paint` stands for.', 'Для `paint` теорема верна. Вопрос в том, что обозначает `paint`.')), key='machine'))

lesson('law-supplier', t('Who guarantees the bound?', 'Кто гарантирует границу?'), 'opaque hypothesis forall',
       t('To say more about an abstract function, a theorem has to receive a law. `smallPaint` takes evidence `bound` that every result of `tint` is below ten. Only then can it promise a small result.\n\nNote the scope of the law. It covers all inputs, although the theorem uses it for one. A caller who can prove the bound for `n` alone cannot apply this theorem.\n\nFor each fact in the conclusion, find out where it comes from: a definition, a law that was supplied, or something outside Lean.',
         'Чтобы сказать об абстрактной функции больше, теорема должна получить закон. `smallPaint` принимает доказательство `bound`, что любой результат `tint` меньше десяти. Только тогда она может обещать маленький результат.\n\nОбратите внимание на область действия закона. Он охватывает все аргументы, хотя теорема использует его для одного. Если граница доказана только для `n`, применить эту теорему нельзя.\n\nДля каждого факта в заключении выясните, откуда он берётся: из определения, из переданного закона или из источника за пределами Lean.'),
       '''theorem smallPaint (n : Nat)
    (bound : ∀ i, tint i < 10) :
    ∃ m, paint n = .ok m ∧ m < 10 :=
  ⟨tint n, rfl, bound n⟩''',
       sort(t('Who is responsible for each fact?', 'Кто отвечает за каждый факт?'),
            [t('The caller of the theorem', 'Тот, кто применяет теорему'), t('The theorem', 'Теорема'), t('Someone outside Lean', 'Кто-то за пределами Lean')],
            t('Separate the inputs of the theorem from its conclusion.', 'Отделите аргументы теоремы от заключения.'),
            t('Lean knows nothing about a real device.', 'О реальном устройстве Lean ничего не знает.'),
            t('`bound` is an input. The success and the small result are the conclusion.', '`bound` — аргумент. Успех и маленький результат — заключение.'),
            item('`∀ i, tint i < 10`', 0, t('It must be supplied as `bound`.', 'Его нужно передать как `bound`.')),
            item('`∃ m, paint n = .ok m ∧ m < 10`', 1, t('The theorem proves this from its input.', 'Это теорема доказывает на основе аргумента.')),
            item(t('The device behaves like `paint`.', 'Устройство ведёт себя как `paint`.'), 2, t('This connection has to be tested or argued separately.', 'Эту связь нужно проверить или обосновать отдельно.'))),
       read(t('You can prove `tint 3 < 10` and nothing else. Can you apply `smallPaint 3`?', 'Вы можете доказать `tint 3 < 10` и больше ничего. Можно ли применить `smallPaint 3`?'),
            t('Look at the full type of `bound`.', 'Посмотрите на полный тип `bound`.'),
            t('The law is required for every `i`.', 'Закон нужен для каждого `i`.'),
            option(t('No, the law must cover all inputs.', 'Нет, закон должен охватывать все аргументы.'), t('The theorem asks for more than its proof needs. A version with a weaker condition would accept `tint n < 10`.', 'Теорема требует больше, чем нужно её доказательству. Версии с более слабым условием хватило бы `tint n < 10`.')),
            option(t('Yes, only `n = 3` is used.', 'Да, используется только `n = 3`.'), t('That is true for the proof, but the input still has the stated type.', 'Для доказательства это верно, но тип аргумента от этого не меняется.')),
            option(t('Yes, Lean fills in the rest.', 'Да, остальное добавит Lean.'), t('Lean cannot invent facts about an abstract function.', 'Lean не может придумать факты об абстрактной функции.')), key='scope'))

term('foundations', 'propext', t('Standard axioms', 'Стандартные аксиомы'),
     t('Ordinary Lean proofs may use `propext`, `Classical.choice` and `Quot.sound`. Any other axiom in a report needs an explanation.',
       'Обычные доказательства в Lean могут использовать `propext`, `Classical.choice` и `Quot.sound`. Любая другая аксиома в отчёте требует объяснения.'),
     'theorem same (P Q : Prop) (h : P ↔ Q) : P = Q := propext h\n#print axioms same', t('The report lists `propext`.', 'В отчёте указана `propext`.'))
term('sorry', 'sorry', t('Gap in a proof', 'Пробел в доказательстве'),
     t('A placeholder that Lean accepts with a warning. In an axiom report it appears as `sorryAx`, even if it is hidden in another lemma.',
       'Заглушка, которую Lean принимает с предупреждением. В отчёте об аксиомах она видна как `sorryAx`, даже если скрыта в другой лемме.'),
     '#check @sorryAx', t('The name in the report is `sorryAx`.', 'В отчёте стоит имя `sorryAx`.'))
lesson('axiom-report', t('What the axiom report does not say', 'О чём отчёт об аксиомах не говорит'), 'foundations sorry axiom',
       t('`#print axioms` also finds axioms that are used indirectly. Three of them belong to the usual foundations of Lean: `propext`, `Classical.choice` and `Quot.sound`. If you see `sorryAx`, some proof is unfinished. Any other name has to be explained.\n\nThe report for `smallPaint` is empty. Yet the theorem depends on the law `bound`. Conditions stand in the type, not in the report. Nor does the report say whether the model fits reality.',
         '`#print axioms` находит и те аксиомы, которые используются косвенно. Три из них относятся к обычным основаниям Lean: `propext`, `Classical.choice` и `Quot.sound`. Если в отчёте есть `sorryAx`, какое-то доказательство не закончено. Любое другое имя требует объяснения.\n\nОтчёт для `smallPaint` пуст. Но теорема зависит от закона `bound`. Условия видны в типе, а не в отчёте. Не говорит отчёт и о том, соответствует ли модель действительности.'),
       '''theorem sameClaim (P Q : Prop) (h : P ↔ Q) : P = Q :=
  propext h

theorem eitherWay (P : Prop) : P ∨ ¬ P :=
  Classical.em P

#print axioms sameClaim
#print axioms eitherWay
#print axioms smallPaint''',
       sort(t('You find these names in axiom reports. How do you react?', 'В отчётах об аксиомах встретились эти имена. Как к ним отнестись?'),
            [t('Usual foundation', 'Обычное основание'), t('Investigate', 'Нужно разобраться')],
            t('Recall the three standard names.', 'Вспомните три стандартных имени.'),
            t('One name shows an unfinished proof, another one was assumed in this course.', 'Одно имя указывает на незаконченное доказательство, ещё одно предположение было принято в этом курсе.'),
            t('Investigate `sorryAx` and `lowFee`.', 'Разбираться нужно с `sorryAx` и `lowFee`.'),
            item('`propext`', 0, t('Equivalent claims are treated as equal.', 'Равносильные утверждения считаются равными.')),
            item('`Classical.choice`', 0, t('Used for classical reasoning such as `P ∨ ¬ P`.', 'Нужна для классических рассуждений, например `P ∨ ¬ P`.')),
            item('`Quot.sound`', 0, t('Belongs to the construction of quotient types.', 'Относится к построению фактортипов.')),
            item('`sorryAx`', 1, t('Somewhere a proof is missing.', 'Где-то не хватает доказательства.')),
            item('`lowFee`', 1, t('This was an assumption from an earlier lesson. It needs its own justification.', 'Это предположение из предыдущего урока. Ему нужно отдельное обоснование.'))),
       read(t('The report for a theorem is empty. What may you conclude?', 'Отчёт для теоремы пуст. Какой вывод можно сделать?'),
            t('Compare with `smallPaint`.', 'Сравните с `smallPaint`.'),
            t('The report concerns the proof, not the conditions.', 'Отчёт относится к доказательству, а не к условиям.'),
            option(t('Its proof uses no axioms.', 'Её доказательство не использует аксиом.'), t('You still have to read the conditions and the definitions.', 'Условия и определения всё равно нужно прочитать.')),
            option(t('It has no conditions.', 'У неё нет условий.'), t('`smallPaint` has an empty report and the condition `bound`.', 'У `smallPaint` отчёт пуст, а условие `bound` есть.')),
            option(t('It describes the real system correctly.', 'Она правильно описывает реальную систему.'), t('Lean does not compare the model with reality.', 'Lean не сравнивает модель с действительностью.')), key='empty-report'))

term('attribute', '@[…]', t('Attribute', 'Атрибут'),
     t('A note for Lean about how to use a declaration, for example whether to unfold it. It is not a condition of a theorem.', 'Пометка для Lean о том, как использовать объявление, например раскрывать ли его. Условием теоремы она не является.'),
     '@[irreducible] def hidden : Nat := 4', t('Lean will not normally unfold `hidden` on its own.', 'Сам Lean обычно не будет раскрывать `hidden`.'))
lesson('navigation', t('Find your way through the source', 'Ориентируемся в исходном коде'), 'signature print attribute import',
       t('With a few commands you can find every meaning yourself. Start with `#check @name` for the inputs, then `#print` for the declaration, then check single fields and rules. The option in the last lines shows even the arguments Lean normally hides.\n\nSource files also contain words that only organize names or unfolding. They add no condition. The table explains the most common ones.\n\nA project may also run its own checks during compilation, for example with `run_elab`. In such code, two backticks before a name give the full name of the declaration Lean finds. Read what the check compares. If it compares only names, it will not notice a changed definition.',
         'С помощью нескольких команд можно самостоятельно выяснить любой смысл. Начните с `#check @name`, чтобы увидеть аргументы, затем посмотрите объявление через `#print`, потом отдельные поля и правила. Параметр в последних строках показывает даже те аргументы, которые Lean обычно скрывает.\n\nВ исходном коде есть и слова, которые лишь управляют именами или раскрытием определений. Условий они не добавляют. Самые частые объяснены в таблице.\n\nПроект может запускать при компиляции и собственные проверки, например через `run_elab`. Две обратные кавычки перед именем в таком коде дают полное имя найденного объявления. Прочитайте, что именно сравнивается. Если только имена, изменённое определение останется незамеченным.'),
       '''#check @Catalogue.sound
#print Walk
#check @Walk.advance

set_option pp.explicit true in
#check roomLeft''',
       sort(t('Which words can restrict what a theorem promises?', 'Какие слова могут ограничивать обещание теоремы?'),
            [t('Condition of the claim', 'Условие утверждения'), t('Organizes the source', 'Организация кода')],
            t('A condition appears in the type shown by `#check`.', 'Условие видно в типе, который показывает `#check`.'),
            t('Look for the words from the table.', 'Найдите слова из таблицы.'),
            t('Inputs with a claim as their type are conditions, wherever they are written.', 'Аргументы, тип которых — утверждение, являются условиями, где бы они ни стояли.'),
            item('`(h : n < limit)`', 0, t('The caller has to prove this.', 'Это должен доказать тот, кто применяет теорему.')),
            item(t('`variable (law : ∀ i, tint i < 10)` and `include law`', '`variable (law : ∀ i, tint i < 10)` и `include law`'), 0, t('The second line makes the law an input of the theorems that follow.', 'Вторая строка делает закон аргументом следующих теорем.')),
            item('`open Catalogue hiding sound`', 1, t('It only affects short names.', 'Влияет только на короткие имена.')),
            item('`@[irreducible]`', 1, t('It controls unfolding.', 'Управляет раскрытием.')),
            item('`public import`', 1, t('It passes on an imported module.', 'Передаёт импортированный модуль дальше.'))),
       read(t('A check confirms that the theorem `payment_safe` exists. Someone weakened its claim. Does the check notice?', 'Проверка подтверждает, что теорема `payment_safe` существует. Кто-то ослабил её утверждение. Заметит ли это проверка?'),
            t('What exactly is compared?', 'Что именно сравнивается?'),
            t('The name did not change.', 'Имя не изменилось.'),
            option(t('No, it looks only at the name.', 'Нет, она смотрит только на имя.'), t('A useful check would also compare the type and the definitions in it.', 'Полезная проверка сравнивала бы ещё и тип, и входящие в него определения.')),
            option(t('Yes, Lean rejects weaker claims.', 'Да, Lean отклоняет более слабые утверждения.'), t('A weaker claim can be proved just as correctly.', 'Более слабое утверждение можно доказать столь же корректно.')),
            option(t('Yes, the proof no longer fits.', 'Да, доказательство больше не подойдёт.'), t('Whoever changed the claim could also adapt the proof.', 'Вместе с утверждением могли изменить и доказательство.')), key='name-check'),
       choose(t('Which command shows the type of a single rule of `Walk`?', 'Какая команда покажет тип отдельного правила `Walk`?'),
              t('Rules are constructors with a longer name.', 'Правила — это конструкторы с полным именем.'),
              t('Join the relation and the rule with a dot.', 'Соедините имена отношения и правила точкой.'),
              option('#check @Walk.pause', t('Lean shows the inputs and the result of this rule.', 'Lean покажет аргументы и результат этого правила.')),
              option('#check @Walk', t('This shows the type of the whole relation.', 'Так видно тип всего отношения.')),
              option('#eval Walk.pause', t('There is nothing to compute.', 'Вычислять здесь нечего.')), key='one-rule'),
       table=table([t('In the source', 'В коде'), t('Effect', 'Действие')],
                   ['`open A in …`', t('Short names for one declaration only', 'Короткие имена только для одного объявления')],
                   ['`open Classical in`', t('In the next declaration, `if` may have any claim as its condition', 'В следующем объявлении условием `if` может быть любое утверждение')],
                   ['`_root_.f`', t('Search for the name outside the current namespace', 'Поиск имени вне текущего пространства имён')],
                   [t('`module` and `public section`', '`module` и `public section`'), t('Which names other files can see', 'Какие имена видны другим файлам')],
                   ['`@[expose]`', t('Makes a body visible to other modules', 'Открывает тело определения другим модулям')],
                   ['`@[irreducible]`', t('Lean does not unfold the name on its own', 'Lean сам не раскрывает это имя')],
                   ['`noncomputable`', t('The meaning is exact, but there is no code to run', 'Смысл точный, но исполняемого кода нет')]))
