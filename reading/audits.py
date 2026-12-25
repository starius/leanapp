"""World 4: audit contracts that span several definitions. See course.py."""
from authoring import *

world('audits', t('Audit a contract', 'Проверяем контракт'),
      t('Follow a promise through several definitions. Then read an unfamiliar contract on your own.',
        'Прослеживаем обещание через несколько определений. Затем самостоятельно читаем незнакомый контракт.'))

chapter('guide', t('A promise in several parts', 'Обещание из нескольких частей'),
        t('A tour guide, a catalogue and a device. Find out who guarantees what, and when.',
          'Экскурсовод, каталог и устройство. Выясняем, кто, что и при каких условиях гарантирует.'), 'project')

lesson('guide-inputs', t('What does the guide bring along?', 'Что приносит с собой экскурсовод?'), 'dependent membership structure',
       t('A museum offers two routes, `false` and `true`. For each route a guide picks a number from a catalogue. The type `Guide` contains this choice and a law about it: every picked number is allowed.\n\nRecall the law `sound` in `Catalogue`: allowed numbers are in the list. Two laws from two records together give `pickListed`. Always follow a chain like this to its end before you call something an assumption.',
         'В музее два маршрута: `false` и `true`. Для каждого маршрута экскурсовод выбирает номер из каталога. Тип `Guide` содержит этот выбор и закон о нём: каждый выбранный номер разрешён.\n\nВспомните закон `sound` в `Catalogue`: разрешённые номера есть в списке. Два закона из двух записей вместе дают `pickListed`. Прежде чем назвать что-то предположением, проследите такую цепочку до конца.'),
       '''structure Guide where
  book : Catalogue
  pick : Bool → Nat
  allowed : ∀ route, book.allows (pick route)

theorem pickListed (g : Guide) (route : Bool) :
    g.pick route ∈ g.book.entries :=
  g.book.sound (g.pick route) (g.allowed route)''',
       sort(t('Which facts come with every `g : Guide`?', 'Какие факты верны для любого `g : Guide`?'),
            [t('Comes with `g`', 'Следует из `g`'), t('Not guaranteed', 'Не гарантируется')],
            t('List the laws in `Guide` and in `Catalogue`.', 'Перечислите законы в `Guide` и в `Catalogue`.'),
            t('No field compares the two routes, and no field mentions `Complete`.', 'Ни одно поле не сравнивает два маршрута и не упоминает `Complete`.'),
            t('Both picks are allowed and therefore listed. Nothing more is stated.', 'Оба номера разрешены, а значит, есть в списке. Больше ничего не сказано.'),
            item('`g.book.allows (g.pick true)`', 0, t('This is `allowed` for one route.', 'Это `allowed` для одного маршрута.')),
            item('`g.pick true ∈ g.book.entries`', 0, t('`allowed` and `sound` together give it.', 'Следует из `allowed` и `sound` вместе.')),
            item('`g.pick false ≠ g.pick true`', 1, t('A guide may pick the same number twice.', 'Экскурсовод может дважды выбрать один и тот же номер.')),
            item('`Complete g.book`', 1, t('This would need separate evidence.', 'Для этого нужно отдельное доказательство.'))),
       read(t('The catalogue of a guide has an empty list of entries. Is that possible?', 'У экскурсовода каталог с пустым списком. Возможно ли это?'),
            t('Apply `pickListed` to one route.', 'Примените `pickListed` к одному из маршрутов.'),
            t('What would have to be in the empty list?', 'Что должно было бы находиться в пустом списке?'),
            option(t('No, the picked numbers must be in it.', 'Нет, в нём должны быть выбранные номера.'), t('For every route there is a pick, and it is listed. So the list is not empty.', 'Для каждого маршрута есть выбор, и он есть в списке. Значит, список не пуст.')),
            option(t('Yes, a catalogue may be empty.', 'Да, каталог может быть пустым.'), t('On its own it may. Together with a guide it may not.', 'Сам по себе — может, а вместе с экскурсоводом — нет.')),
            option(t('Yes, if no number is allowed.', 'Да, если ни один номер не разрешён.'), t('Then the guide could not prove `allowed`.', 'Тогда экскурсовод не смог бы доказать `allowed`.')), key='empty-book'))

lesson('guide-device', t('When does the device owe an answer?', 'Когда устройство обязано ответить?'), 'prop-structure except implies',
       t('A visitor’s device may serve only some numbers. `serves` describes which ones, and `read` is a call that can fail.\n\n`Faithful d c` is the contract of a device. For each obligation, write down a row: what must happen, when, for which inputs, and who gives evidence. Here two conditions stand before the obligation: `n` is in the catalogue, and the device serves `n`. If one of them fails, the device owes nothing.',
         'Устройство посетителя может поддерживать лишь часть номеров. Какие именно, описывает `serves`, а `read` — вызов, который может не удаться.\n\n`Faithful d c` — это контракт устройства. Для каждого обязательства записывайте строку: что должно произойти, когда, для каких аргументов и кто это доказывает. Здесь перед обязательством стоят два условия: `n` есть в каталоге, и устройство поддерживает `n`. Если хотя бы одно не выполнено, устройство ничего не обязано.'),
       '''structure Device where
  serves : Nat → Prop
  read : Lookup

structure Faithful (d : Device) (c : Catalogue) :
    Prop where
  copies : ∀ {n}, n ∈ c.entries → d.serves n →
    d.read n = .ok (some n)''',
       sort(t('The catalogue lists 2 and 7. The device serves only 2. Which answers does `Faithful` permit?', 'В каталоге номера 2 и 7. Устройство поддерживает только 2. Какие ответы допускает `Faithful`?'),
            [t('Permitted answer', 'Допустимый ответ'), t('Forbidden answer', 'Недопустимый ответ')],
            t('For each number check both conditions.', 'Для каждого номера проверьте оба условия.'),
            t('Only for number 2 are both met. There only one answer is right.', 'Оба условия выполнены только для номера 2. Там верен лишь один ответ.'),
            t('For 7 and 5 any answer is permitted.', 'Для 7 и 5 допустим любой ответ.'),
            item('`d.read 2 = .ok (some 2)`', 0, t('This is exactly the obligation.', 'Это и есть обязательство.')),
            item('`d.read 7 = .error "off"`', 0, t('The device does not serve 7.', 'Устройство не поддерживает 7.')),
            item('`d.read 2 = .ok none`', 1, t('The call succeeds but does not return the number.', 'Вызов успешен, но номер не возвращён.')),
            item('`d.read 5 = .ok (some 9)`', 0, t('Five is not in the catalogue.', 'Пятёрки нет в каталоге.')),
            item('`d.read 2 = .ok (some 7)`', 1, t('Another number is not the requested one.', 'Возвращён другой номер, а не запрошенный.'))),
       read(t('A device serves nothing and always returns an error. Is it `Faithful`?', 'Устройство ничего не поддерживает и всегда возвращает ошибку. Соответствует ли оно `Faithful`?'),
            t('Replace `serves` by `fun _ => False`.', 'Подставьте `fun _ => False` вместо `serves`.'),
            t('The second condition can never be met.', 'Второе условие никогда не выполняется.'),
            option(t('Yes, for every catalogue', 'Да, для любого каталога'), t('No obligation is ever triggered. So `Faithful` alone is a weak promise.', 'Ни одно обязательство не возникает. Поэтому само по себе `Faithful` — слабое обещание.')),
            option(t('No, it always fails.', 'Нет, оно всегда даёт сбой.'), t('Failures are allowed for numbers it does not serve.', 'Для неподдерживаемых номеров сбой допустим.')),
            option(t('Only for an empty catalogue', 'Только для пустого каталога'), t('Listed numbers cause no obligation either, because none is served.', 'Номера из каталога тоже ни к чему не обязывают, ведь ни один не поддерживается.')), key='silent'),
       read(t('Which sentence states the obligation exactly?', 'Какое предложение точно передаёт обязательство?'),
            t('Keep both conditions and the whole result.', 'Сохраните оба условия и весь результат.'),
            t('Reject a sentence that turns the arrow around.', 'Отбросьте предложение, в котором стрелка перевёрнута.'),
            option(t('Reading a listed number that the device serves succeeds and returns that number.', 'Чтение номера, который есть в каталоге и поддерживается устройством, успешно и возвращает этот номер.'), t('Both guards, success and the exact value are present.', 'Есть оба условия, успех и точное значение.')),
            option(t('Every number the device returns is in the catalogue.', 'Каждый возвращённый устройством номер есть в каталоге.'), t('This makes a successful answer the premise. The contract does not say that.', 'Здесь посылкой стал успешный ответ. Контракт этого не утверждает.')),
            option(t('Reading a listed number always succeeds.', 'Чтение номера из каталога всегда успешно.'), t('The condition `d.serves n` is missing.', 'Пропущено условие `d.serves n`.')), key='exact-row'))

lesson('guide-promise', t('What is fixed before the device is known?', 'Что определено ещё до выбора устройства?'), 'exists forall precedence by',
       t('Read the theorem in three layers. First its condition: the guide picks two different numbers. Then `∃ f`: one choice of numbers, with two facts about it. Only after that comes `∀ d`, for every device.\n\nWhatever stands before `∀ d` cannot depend on the device. `Visible` says that a read succeeds with a listed number equal to the requested one.\n\nThe proof is hidden for now. You do not need it to understand the promise.',
         'Читайте теорему в три слоя. Сначала условие: экскурсовод выбирает два разных номера. Затем `∃ f`: один выбор номеров и два факта о нём. И только потом `∀ d` — для любого устройства.\n\nВсё, что стоит до `∀ d`, не может зависеть от устройства. `Visible` означает, что чтение успешно возвращает номер из каталога, равный запрошенному.\n\nДоказательство пока скрыто. Чтобы понять обещание, оно не нужно.'),
       '''def Visible (d : Device) (c : Catalogue)
    (n : Nat) : Prop :=
  ∃ m ∈ c.entries, d.read n = .ok (some m) ∧ m = n

theorem twoRoutes {g : Guide}
    (apart : g.pick false ≠ g.pick true) :
    ∃ f : Bool → Nat,
      (∀ b, f b ∈ g.book.entries) ∧ f false ≠ f true ∧
      ∀ d : Device, Faithful d g.book →
        (∀ b, d.serves (f b)) →
        ∀ b, Visible d g.book (f b) := by''',
       sort(t('When is each fact available?', 'Когда становится известен каждый факт?'),
            [t('Before any device', 'До выбора устройства'), t('Only for a suitable device', 'Только для подходящего устройства')],
            t('Find `∀ d` in the claim.', 'Найдите в утверждении `∀ d`.'),
            t('A device is suitable if it is faithful and serves both numbers.', 'Устройство подходит, если оно точно читает каталог и поддерживает оба номера.'),
            t('Only `Visible` stands after the two conditions about the device.', 'После двух условий об устройстве стоит только `Visible`.'),
            item('`f false ∈ g.book.entries`', 0, t('This is part of the first conjunct.', 'Это часть первого члена конъюнкции.')),
            item('`f false ≠ f true`', 0, t('This stands before `∀ d` as well.', 'Это тоже стоит до `∀ d`.')),
            item('`Visible d g.book (f true)`', 1, t('This part needs `Faithful d g.book` and that both numbers are served.', 'Для этой части нужны `Faithful d g.book` и поддержка обоих номеров.')),
            item(t('the choice of `f`', 'выбор `f`'), 0, t('The witness is fixed before a device is mentioned.', 'Свидетель определён до того, как речь зайдёт об устройстве.'))),
       read(t('Two visitors have different devices. Do they need different functions `f`?', 'У двух посетителей разные устройства. Нужны ли им разные функции `f`?'),
            t('Compare the order of `∃ f` and `∀ d`.', 'Сравните порядок `∃ f` и `∀ d`.'),
            t('The witness comes first.', 'Сначала появляется свидетель.'),
            option(t('No, one `f` works for all suitable devices.', 'Нет, одна `f` годится для всех подходящих устройств.'), t('With the reverse order, every device could have its own choice.', 'При обратном порядке у каждого устройства мог бы быть свой выбор.')),
            option(t('Yes, `f` is chosen for each device.', 'Да, `f` выбирается для каждого устройства.'), t('That would be `∀ d, ∃ f`.', 'Тогда было бы `∀ d, ∃ f`.')),
            option(t('Yes, because the devices serve different numbers.', 'Да, ведь устройства поддерживают разные номера.'), t('Serving both numbers of the fixed `f` is a condition on the device.', 'Поддержка обоих номеров заданной `f` — условие для устройства.')), key='one-choice'),
       read(t('Does the theorem say that `f` is the guide’s own `g.pick`?', 'Утверждает ли теорема, что `f` — это `g.pick` самого экскурсовода?'),
            t('List what is stated about `f`.', 'Перечислите, что сказано о `f`.'),
            t('Look for an equation between `f` and `g.pick`.', 'Поищите равенство между `f` и `g.pick`.'),
            option(t('No, it promises only some suitable `f`.', 'Нет, обещана лишь какая-то подходящая `f`.'), t('The proof uses `g.pick`, but the claim does not say so.', 'Доказательство использует `g.pick`, но в утверждении этого нет.')),
            option(t('Yes, because `g` picks the numbers.', 'Да, ведь номера выбирает `g`.'), t('This would have to be written in the claim, for example as `f = g.pick`.', 'Это нужно было бы записать в утверждении, например `f = g.pick`.')),
            option(t('Yes, because no other choice is possible.', 'Да, ведь другой выбор невозможен.'), t('Swapping the two numbers, for example, also gives a suitable `f`.', 'Например, если поменять два номера местами, снова получится подходящая `f`.')), key='which-witness'),
       proof='''  let listed := fun b => g.book.sound (g.pick b) (g.allowed b)
  exact ⟨g.pick, listed, apart, fun _ law serves b =>
    ⟨g.pick b, listed b, law.copies (listed b) (serves b), rfl⟩⟩''')

lesson('guide-limits', t('Reject the stronger reading', 'Отвергаем слишком сильное прочтение'), 'forall exists implies',
       t('A paraphrase can be wrong although it sounds almost the same. Typical mistakes are a dropped condition, a changed order of choices and a promise that something will happen.\n\nThe example below meets all conditions at once. It shows that the theorem is not empty talk: such a guide and such a device can exist. It says nothing about a device you can buy.',
         'Пересказ может звучать почти так же и всё же быть неверным. Типичные ошибки: пропущено условие, изменён порядок выбора или добавлено обещание, что нечто произойдёт.\n\nПример ниже удовлетворяет всем условиям сразу. Он показывает, что теорема не бессодержательна: такие экскурсовод и устройство возможны. Об устройстве из магазина он ничего не говорит.'),
       '''def smallGuide : Guide where
  book := {
    entries := [2, 7]
    allows := fun n => n ∈ [2, 7]
    sound := fun _ h => h }
  pick b := if b then 7 else 2
  allowed b := by cases b <;> simp

def screen : Device where
  serves _ := True
  read n := .ok (some n)

theorem screenFaithful :
    Faithful screen smallGuide.book :=
  ⟨fun _ _ => rfl⟩''',
       sort(t('The guide picks two different numbers. What does the conclusion of `twoRoutes` promise?', 'Экскурсовод выбрал два разных номера. Что обещает заключение `twoRoutes`?'),
            [t('Promised', 'Обещано'), t('Not promised', 'Не обещано')],
            t('Search for each sentence in the claim.', 'Найдите каждое предложение в утверждении.'),
            t('Conditions about the device are not results.', 'Условия на устройство — это не результаты.'),
            t('Promised are two different listed numbers and their visibility on every suitable device.', 'Обещаны два разных номера из каталога и их показ на каждом подходящем устройстве.'),
            item(t('Both numbers are in the catalogue.', 'Оба номера есть в каталоге.'), 0, t('This is the first fact about `f`.', 'Это первый факт о `f`.')),
            item(t('Some device serves both numbers.', 'Какое-то устройство поддерживает оба номера.'), 1, t('Serving them is a condition. The theorem does not provide a device.', 'Поддержка номеров — условие. Самого устройства теорема не даёт.')),
            item(t('A faithful device that serves both numbers shows both.', 'Точное устройство, которое поддерживает оба номера, покажет оба.'), 0, t('This is the last part of the claim.', 'Это последняя часть утверждения.')),
            item(t('A device that shows them today will do so tomorrow.', 'Устройство, которое показывает их сегодня, покажет и завтра.'), 1, t('Time does not occur in the claim. For a changed device the conditions have to be checked again.', 'О времени в утверждении нет ни слова. Если устройство изменилось, условия нужно проверить заново.')),
            item(t('The catalogue has no repeated entries.', 'В каталоге нет повторов.'), 1, t('`Complete` is not mentioned anywhere.', '`Complete` нигде не упоминается.'))),
       read(t('What does `screenFaithful` show?', 'Что показывает `screenFaithful`?'),
            t('It is a statement about two definitions in this file.', 'Это утверждение о двух определениях из этого файла.'),
            t('An example can show that conditions are possible.', 'Пример может показать, что условия выполнимы.'),
            option(t('The conditions can be met together.', 'Условия выполнимы одновременно.'), t('With `smallGuide` and `screen` you can apply the theorem.', 'К `smallGuide` и `screen` теорему можно применить.')),
            option(t('Every device is faithful.', 'Любое устройство точное.'), t('One example does not prove a claim about all devices.', 'Один пример не доказывает утверждения обо всех устройствах.')),
            option(t('Real devices show the right number.', 'Реальные устройства показывают верный номер.'), t('`screen` is a definition. Its connection to a product has to be examined outside Lean.', '`screen` — это определение. Связь с реальным изделием проверяют вне Lean.')), key='example'),
       read(t('Someone proves `A ∨ B` and gives an example in which `A` holds. What about `B`?', 'Доказано `A ∨ B`, и приведён пример, где верно `A`. Что можно сказать о `B`?'),
            t('What does a disjunction promise?', 'Что обещает дизъюнкция?'),
            t('One side is enough.', 'Достаточно одной части.'),
            option(t('We do not know whether `B` is possible.', 'Неизвестно, возможно ли `B`.'), t('To show that both outcomes occur, you need an example for each.', 'Чтобы показать, что бывают оба исхода, нужен пример для каждого.')),
            option(t('`B` holds in another case.', '`B` верно в другом случае.'), t('Perhaps `A` always holds.', 'Возможно, `A` верно всегда.')),
            option(t('`B` is false.', '`B` ложно.'), t('Both sides may hold at the same time.', 'Обе части могут быть верны одновременно.')), key='two-outcomes'),
       after=t('One possible reading: For every guide with two different picks there are two different listed numbers, one for each route. They do not depend on a device. On every device that faithfully reads this catalogue and serves both numbers, reading either of them succeeds and returns that number.\n\nThe caller supplies the difference of the two picks. Whoever uses the result for a device also supplies `Faithful` and the fact that both numbers are served. The theorem does not provide such a device. In this model one is easy to build, as `screen` shows. About other devices and about later times the theorem says nothing.',
               'Один из возможных пересказов: для каждого экскурсовода с двумя разными выбранными номерами есть два разных номера из каталога, по одному на маршрут. От устройства они не зависят. На любом устройстве, которое точно читает этот каталог и поддерживает оба номера, чтение каждого из них успешно и возвращает этот же номер.\n\nТот, кто применяет теорему, доказывает, что выбранные номера различны. Тот, кто использует результат для устройства, доказывает ещё `Faithful` и поддержку обоих номеров. Самого устройства теорема не даёт. В этой модели его легко построить: пример — `screen`. О других устройствах и о том, что будет потом, теорема ничего не говорит.'))

lesson('audit-method', t('A method for unfamiliar contracts', 'Метод для незнакомых контрактов'), 'signature print foundations',
       t('Use the same four steps every time. Cover the proof and give every input its own line. Unfold each named condition with its actual arguments. Write one row for every obligation. Finally, test the edges: an empty list, a failed call, a condition that never applies.\n\nThe table shows the row for the device from the last lessons. Now read the short theorem below in the same way. `Accurate` comes from the lesson about answers of a lookup.',
         'Каждый раз действуйте в четыре шага. Закройте доказательство и выпишите каждый аргумент отдельной строкой. Раскройте каждое именованное условие с его аргументами. Для каждого обязательства заполните строку. Наконец, проверьте крайние случаи: пустой список, неудачный вызов, условие, которое никогда не выполняется.\n\nВ таблице — строка об устройстве из предыдущих уроков. Теперь прочитайте так же короткую теорему ниже. `Accurate` определено в уроке об ответах поиска.'),
       '''theorem shelfHas {look : Lookup} {xs : List Nat}
    (law : Accurate look xs) {i : Nat}
    (h : i < xs.length) :
    ∃ n ∈ xs, look i = .ok (some n) := by''',
       sort(t('Fill in the row for `look`. Where does each entry belong?', 'Заполните строку для `look`. Куда относится каждая запись?'),
            [t('Obligation', 'Обязательство'), t('Scope', 'Область'), t('Evidence', 'Доказательство')],
            t('Unfold `Accurate look xs`.', 'Раскройте `Accurate look xs`.'),
            t('The obligation says what happens. The scope says for which inputs.', 'Обязательство говорит, что происходит, область — для каких аргументов.'),
            t('`law` is the evidence. The words “every `i`” describe the scope.', 'Доказательство — это `law`. Слова «любое `i`» описывают область.'),
            item(t('The call succeeds.', 'Вызов успешен.'), 0, t('This is `look i = .ok answer`.', 'Это `look i = .ok answer`.')),
            item(t('The answer fits the list.', 'Ответ согласован со списком.'), 0, t('This is the claim selected by `match`.', 'Это утверждение, которое выбирает `match`.')),
            item(t('Every `i`, even past the end', 'Любое `i`, даже за концом списка'), 1, t('`Accurate` starts with `∀ i` without a condition.', '`Accurate` начинается с `∀ i` без условий.')),
            item(t('`law`, supplied by the caller', '`law`, которое передаёт вызывающая сторона'), 2, t('The theorem relies on it without proving it.', 'Теорема опирается на него, но не доказывает.'))),
       read(t('Which edge case shows why the condition `h` is needed?', 'Какой крайний случай показывает, зачем нужно условие `h`?'),
            t('Try the empty list.', 'Возьмите пустой список.'),
            t('What does an accurate lookup answer there?', 'Что ответит на нём точный поиск?'),
            option(t('An empty list: every answer is `.ok none`.', 'Пустой список: любой ответ — `.ok none`.'), t('Then there is no member `n` that could be returned.', 'Тогда нет элемента `n`, который можно вернуть.')),
            option(t('A failing lookup: it returns `.error`.', 'Поиск со сбоем: он возвращает `.error`.'), t('This is excluded by `law`, not by `h`.', 'Это исключает `law`, а не `h`.')),
            option(t('A list with repeated entries', 'Список с повторами'), t('For such a list the theorem holds without difficulty.', 'Для такого списка теорема верна без всяких оговорок.')), key='edge'),
       read(t('Which paraphrase is exact?', 'Какой пересказ точен?'),
            t('Check the condition, success and membership.', 'Проверьте условие, успех и принадлежность.'),
            t('Reject what the claim does not mention.', 'Отбросьте то, чего нет в утверждении.'),
            option(t('An accurate lookup succeeds at every position of the list and returns a member of it.', 'Точный поиск для каждой позиции списка успешен и возвращает его элемент.'), t('The claim does not even say that `n` stands at position `i`. That follows from `law` separately.', 'О том, что `n` стоит именно на позиции `i`, здесь даже не сказано. Это отдельно следует из `law`.')),
            option(t('Every lookup returns a member of the list.', 'Любой поиск возвращает элемент списка.'), t('Both conditions are missing.', 'Пропущены оба условия.')),
            option(t('An accurate lookup returns different members for different positions.', 'Для разных позиций точный поиск возвращает разные элементы.'), t('In a list with repetitions the answers can be equal.', 'В списке с повторами ответы могут совпасть.')), key='paraphrase'),
       table=table([t('Question', 'Вопрос'), t('Row for the device', 'Строка об устройстве')],
                   [t('Inputs', 'Аргументы'), t('a number `n`', 'номер `n`')],
                   [t('Obligation', 'Обязательство'), '`d.read n = .ok (some n)`'],
                   [t('When?', 'Когда?'), t('`n` is listed and served', '`n` есть в каталоге и поддерживается')],
                   [t('Scope', 'Область'), t('every such number', 'каждый такой номер')],
                   [t('Evidence', 'Доказательство'), t('`Faithful d g.book`, supplied by the user of the theorem', '`Faithful d g.book`, его передаёт тот, кто применяет теорему')]),
       proof='''  obtain ⟨answer, ok, fits⟩ := law i
  cases answer with
  | none => exact absurd h (Nat.not_lt.mpr fits)
  | some n => exact ⟨n, List.mem_of_getElem? fits, ok⟩''')

chapter('outbox', t('Final reading: an outbox', 'Итоговое чтение: исходящие сообщения'),
        t('A contract you have not seen before. Hints point the way but do not give the answer.',
          'Контракт, которого вы ещё не видели. Подсказки указывают путь, но не раскрывают ответ.'), 'project')

lesson('outbox-parts', t('A key and a transport', 'Ключ и транспорт'), 'opaque prop-structure except',
       t('A program sends messages from a queue. A message is a number. Before sending, it computes a key for the message with `msgKey`.\n\nA transport receives the number of the attempt and a key. It can fail, refuse the key with `.ok false` or accept it with `.ok true`. `stored k` says that the key `k` was kept on the other side.\n\nStart your audit here. What do you know about `msgKey`? When does `Honest` oblige the transport to anything?',
         'Программа отправляет сообщения из очереди. Сообщение — это число. Перед отправкой программа вычисляет для него ключ с помощью `msgKey`.\n\nТранспорт получает номер попытки и ключ. Он может дать сбой, отклонить ключ ответом `.ok false` или принять ответом `.ok true`. `stored k` означает, что ключ `k` сохранён на другой стороне.\n\nНачните проверку отсюда. Что известно о `msgKey`? Когда `Honest` к чему-то обязывает транспорт?'),
       '''opaque msgKey : Nat → Nat

structure Transport where
  serves : Nat → Prop
  stored : Nat → Prop
  send : Nat → Nat → Except String Bool

structure Honest (t : Transport) : Prop where
  keeps : ∀ {i k}, t.serves k →
    t.send i k = .ok true → t.stored k''',
       sort(t('Given `Honest t` and `t.serves 4`, what follows from each answer?', 'Дано `Honest t` и `t.serves 4`. Что следует из каждого ответа?'),
            ['`t.stored 4`', t('Nothing about 4', 'Ничего о ключе 4')],
            t('Compare each answer with the second premise of `keeps`.', 'Сравните каждый ответ со второй посылкой `keeps`.'),
            t('Check the key, the success and the Boolean.', 'Проверьте ключ, успех вызова и логическое значение.'),
            t('The number of the attempt can be anything. Everything else has to match.', 'Номер попытки может быть любым. Всё остальное должно совпасть.'),
            item('`t.send 0 4 = .ok true`', 0, t('Both premises are met.', 'Обе посылки выполнены.')),
            item('`t.send 0 4 = .ok false`', 1, t('The call succeeded, but the key was refused.', 'Вызов успешен, но ключ отклонён.')),
            item('`t.send 9 4 = .ok true`', 0, t('The law covers every attempt number `i`.', 'Закон охватывает любой номер попытки `i`.')),
            item('`t.send 0 4 = .error "busy"`', 1, t('The law says nothing about failures. The key may still have arrived.', 'О сбоях закон ничего не говорит. Ключ всё же мог дойти.')),
            item('`t.send 0 5 = .ok true`', 1, t('This answer concerns another key.', 'Этот ответ относится к другому ключу.'))),
       read(t('Can two different messages have the same key?', 'Могут ли у двух разных сообщений совпасть ключи?'),
            t('What does the declaration of `msgKey` tell you?', 'Что говорит объявление `msgKey`?'),
            t('Look for a law about different inputs.', 'Поищите закон о разных аргументах.'),
            option(t('It is not excluded.', 'Это не исключено.'), t('Only the type of the function is known. A theorem that needs distinct keys must ask for a law.', 'Известен только тип функции. Теорема, которой нужны разные ключи, должна потребовать закон.')),
            option(t('No, keys identify messages.', 'Нет, ключ однозначно определяет сообщение.'), t('The name suggests it, but no declaration states it.', 'Имя на это намекает, но ни в одном объявлении этого нет.')),
            option(t('Yes, this is proved.', 'Да, это доказано.'), t('Neither equality nor difference of such keys is proved.', 'Не доказано ни совпадение таких ключей, ни различие.')), key='collision',
            last=t('Read the first line literally. It contains a name and a type, nothing else.', 'Прочитайте первую строку буквально. В ней только имя и тип.')),
       read(t('A transport answers `.ok true` for a key it does not serve. Does this break `Honest`?', 'Транспорт отвечает `.ok true` на ключ, который не поддерживает. Нарушает ли это `Honest`?'),
            t('Count the premises of `keeps`.', 'Посчитайте посылки `keeps`.'),
            t('All of them must hold before the law obliges anyone.', 'Закон к чему-то обязывает, только если выполнены все посылки.'),
            option(t('No, for such keys nothing is promised.', 'Нет, для таких ключей ничего не обещано.'), t('An accepted key may then be lost without breaking the contract.', 'Такой принятый ключ может потеряться, и контракт не будет нарушен.')),
            option(t('Yes, it must refuse such keys.', 'Да, такие ключи нужно отклонять.'), t('No field demands a refusal.', 'Ни одно поле не требует отказа.')),
            option(t('Yes, it has to store the key.', 'Да, ключ нужно сохранить.'), t('The premise `t.serves k` is not met.', 'Не выполнена посылка `t.serves k`.')), key='unserved',
            last=t('Write the law as a sentence with two “if” parts. Which one is not met?', 'Запишите закон предложением с двумя «если». Какое из них не выполнено?')),
       independent=True)

lesson('outbox-rules', t('Which histories are possible?', 'Какие истории возможны?'), 'rules indices uint8',
       t('An `Attempt` records a key and the answer. `Outbox` describes which logs can arise.\n\nWork through the rule `attempt` on your own. What stays fixed? What does it need? Which entry does it add, and on which side? Is the counter of type `UInt8` safe from wrapping around?\n\nIf you get stuck, build the log for a queue with one message and limit two by hand.',
         '`Attempt` хранит ключ и ответ. `Outbox` описывает, какие журналы возможны.\n\nРазберите правило `attempt` самостоятельно. Что остаётся неизменным? Что ему нужно? Какую запись оно добавляет и с какой стороны? Защищён ли счётчик типа `UInt8` от переполнения?\n\nЕсли возникнут трудности, постройте вручную журнал для очереди с одним сообщением и границы два.'),
       '''structure Attempt where
  key : Nat
  answer : Except String Bool

inductive Outbox (t : Transport) (queue : List Nat)
    (limit : UInt8) : List Attempt → UInt8 → Prop where
  | start : Outbox t queue limit [] 0
  | attempt {log n m}
      (prior : Outbox t queue limit log n)
      (waiting : m ∈ queue) (room : n < limit) :
      Outbox t queue limit
        (⟨msgKey m, t.send n.toNat (msgKey m)⟩ :: log)
        (n + 1)''',
       sort(t('The queue is `[4]` and the limit is two. What can happen?', 'Очередь — `[4]`, граница равна двум. Что может произойти?'),
            [t('Possible', 'Возможно'), t('Excluded', 'Исключено')],
            t('Try to apply the rule `attempt` in each case.', 'В каждом случае попробуйте применить правило `attempt`.'),
            t('Check only the premises that are really there.', 'Проверяйте только те посылки, которые действительно есть.'),
            t('The rule looks at the queue and the counter. Does it look at earlier answers?', 'Правило смотрит на очередь и счётчик. Смотрит ли оно на прежние ответы?'),
            item(t('Message 4 is sent twice.', 'Сообщение 4 отправлено дважды.'), 0, t('A message stays in the queue, because `queue` never changes.', 'Сообщение остаётся в очереди: `queue` не меняется.')),
            item(t('Message 5 is sent.', 'Отправлено сообщение 5.'), 1, t('`waiting` requires a message from the queue.', '`waiting` требует сообщение из очереди.')),
            item(t('Three attempts are made.', 'Сделано три попытки.'), 1, t('After two attempts `room` can no longer be proved.', 'После двух попыток `room` уже не доказать.')),
            item(t('Message 4 is sent again after `.ok true`.', 'Сообщение 4 отправлено снова после `.ok true`.'), 0, t('No premise looks at an earlier answer.', 'Ни одна посылка не учитывает прежний ответ.')),
            item(t('No attempt is made at all.', 'Не сделано ни одной попытки.'), 0, t('`start` alone is a complete history.', 'Одно правило `start` — уже полная история.'))),
       read(t('The counter is a `UInt8`. Can `n + 1` wrap around to zero in the rule?', 'Счётчик имеет тип `UInt8`. Может ли `n + 1` в этом правиле снова стать нулём?'),
            t('For which `n` would this happen?', 'При каком `n` это произошло бы?'),
            t('Compare that value with the premise `room`.', 'Сравните это значение с посылкой `room`.'),
            option(t('No, `room` excludes the value 255.', 'Нет, `room` исключает значение 255.'), t('`limit` is at most 255, so `n` is at most 254.', '`limit` не больше 255, поэтому `n` не больше 254.')),
            option(t('Yes, if the limit is 255.', 'Да, если граница равна 255.'), t('Even then `n < 255` is required before the step.', 'Даже тогда перед шагом нужно `n < 255`.')),
            option(t('No, `UInt8` stops at 255.', 'Нет, `UInt8` останавливается на 255.'), t('The type wraps around. The premise provides the protection.', 'Этот тип считает по кругу. Защищает именно посылка.')), key='wrap',
            last=t('Can a byte be smaller than another byte and still be the largest one?', 'Может ли байт быть меньше другого байта и при этом быть наибольшим?')),
       read(t('In a log of three attempts, which entry has the attempt number zero?', 'В журнале три попытки. У какой записи номер попытки ноль?'),
            t('Find out which number is passed to `send`.', 'Выясните, какое число передаётся в `send`.'),
            t('Find out on which side a new entry is added.', 'Выясните, с какой стороны добавляется новая запись.'),
            option(t('The rightmost one', 'У самой правой'), t('The first attempt used the counter zero, and later entries were added on its left.', 'Первая попытка сделана при счётчике ноль, а следующие записи добавлены слева от неё.')),
            option(t('The leftmost one', 'У самой левой'), t('This is the newest attempt. It has the number two.', 'Это самая новая попытка, её номер — два.')),
            option(t('None, counting starts at one.', 'Ни у какой: счёт начинается с единицы.'), t('The call uses the counter before it is increased.', 'В вызове используется счётчик до увеличения.')), key='oldest',
            last=t('Write down the first two applications of the rule, one below the other.', 'Выпишите друг под другом первые два применения правила.')),
       independent=True)

lesson('outbox-audit', t('Read the contract', 'Читаем контракт'), 'precedence bounded signature',
       t('Here is the whole claim. Its proof stays hidden until you have answered.\n\nWork on it as you learned. Before you answer, write one row for each dependency in your notes: the queue with its history, the key function and the transport. For each row note the inputs, the exact obligation, when it applies, for which cases and where the evidence comes from.\n\nThen say in one sentence what holds for every transport, and what holds only under conditions.',
         'Перед вами всё утверждение. Доказательство скрыто, пока вы не ответите.\n\nДействуйте по изученному методу. Прежде чем отвечать, запишите в заметках по строке для каждой зависимости: очередь с её историей, функция ключа и транспорт. В каждой строке укажите аргументы, точное обязательство, когда оно действует, для каких случаев и откуда берётся доказательство.\n\nЗатем сформулируйте одним предложением, что верно для любого транспорта, а что — только при условиях.'),
       '''theorem outboxAudit {t : Transport} {queue : List Nat}
    {limit : UInt8} {log : List Attempt} {n : UInt8}
    (run : Outbox t queue limit log n) :
    log.length ≤ limit.toNat ∧
    (∀ a ∈ log, ∃ m ∈ queue, a.key = msgKey m) ∧
    (Honest t → ∀ a ∈ log, t.serves a.key →
      a.answer = .ok true → t.stored a.key) := by''',
       sort(t('For which transports does each statement hold?', 'Для каких транспортов верно каждое утверждение?'),
            [t('Every transport', 'Для любого'), t('Only with `Honest t`', 'Только с `Honest t`'), t('Not promised', 'Не обещано')],
            t('Restore the brackets around the three parts of the conclusion.', 'Восстановите скобки вокруг трёх частей заключения.'),
            t('Find the part in which each statement occurs, and its premises.', 'Найдите часть, к которой относится утверждение, и её посылки.'),
            t('For a statement that occurs in no part, check whether it follows from the definitions. That it sounds plausible is not enough.', 'Если утверждения нет ни в одной части, проверьте, следует ли оно из определений. Правдоподобия недостаточно.'),
            item(t('The log has at most `limit` entries.', 'В журнале не больше `limit` записей.'), 0, t('This is the first part. It follows from `run` alone.', 'Это первая часть. Она следует из одного лишь `run`.')),
            item(t('Every key in the log belongs to a message in the queue.', 'Каждый ключ в журнале относится к сообщению из очереди.'), 0, t('This is the second part.', 'Это вторая часть.')),
            item(t('An accepted key that is served is stored.', 'Принятый ключ, который поддерживается, сохранён.'), 1, t('This is the third part. It begins with `Honest t`.', 'Это третья часть. Она начинается с `Honest t`.')),
            item(t('Every message in the queue is sent at some time.', 'Каждое сообщение из очереди когда-нибудь отправляется.'), 2, t('The second part leads from the log to the queue, not back.', 'Вторая часть ведёт от журнала к очереди, а не наоборот.')),
            item(t('A failed message is sent again.', 'После сбоя сообщение отправляется снова.'), 2, t('A new attempt is permitted but not required.', 'Новая попытка разрешена, но не обязательна.'))),
       read(t('Which paraphrase of the third part is exact?', 'Какой пересказ третьей части точен?'),
            t('Mark all premises before the last arrow.', 'Отметьте все посылки до последней стрелки.'),
            t('Compare each sentence with your list of premises.', 'Сравните каждое предложение со своим списком посылок.'),
            option(t('If the transport is honest, every recorded key that it serves and accepted is stored.', 'Если транспорт честный, каждый записанный ключ, который он поддерживает и принял, сохранён.'), t('It names all four premises: honesty, the entry in the log, serving and acceptance.', 'Названы все четыре посылки: честность, запись в журнале, поддержка и принятие.')),
            option(t('If the transport is honest, every key sent successfully is stored.', 'Если транспорт честный, каждый успешно отправленный ключ сохранён.'), t('A successful call may answer `false`. The condition of serving is missing as well.', 'Успешный вызов может ответить `false`. Кроме того, пропущено условие поддержки.')),
            option(t('An honest transport stores every key it serves.', 'Честный транспорт сохраняет каждый ключ, который поддерживает.'), t('Without an entry in the log and an acceptance nothing is promised.', 'Без записи в журнале и принятия ничего не обещано.')), key='exact',
            last=t('A sentence is too strong as soon as one premise is missing or “accepted” has become “successful”.', 'Предложение слишком сильное, если пропала хотя бы одна посылка или «принят» превратилось в «успешно отправлен».')),
       read(t('Who has to provide evidence for `Honest t`?', 'Кто должен предоставить доказательство `Honest t`?'),
            t('Look at which side of the main colon it stands.', 'Посмотрите, по какую сторону главного двоеточия оно стоит.'),
            t('It is a premise inside the conclusion.', 'Это посылка внутри заключения.'),
            option(t('Whoever wants to use the third part', 'Тот, кто хочет использовать третью часть'), t('The first two parts can be used without it.', 'Первыми двумя частями можно пользоваться и без него.')),
            option(t('Everyone who applies the theorem', 'Каждый, кто применяет теорему'), t('The theorem itself needs only `run`.', 'Самой теореме нужно только `run`.')),
            option(t('The theorem proves it.', 'Его доказывает теорема.'), t('It stands to the left of an arrow, so it is required, not delivered.', 'Оно стоит слева от стрелки, то есть требуется, а не доказывается.')), key='who',
            last=t('Which parts of the conclusion can you use if you have only `run`?', 'Какими частями заключения можно воспользоваться, имея только `run`?')),
       independent=True,
       after=t('Compare this with your notes. The app does not check them.\n\nHistory: `run` is supplied by the caller. Every step needs a message from the queue and room in the counter. That gives the first two parts for every transport.\n\nKey function: `msgKey` is fixed but not described. Equal messages have equal keys. Different messages may have equal keys too.\n\nTransport: whoever uses the third part supplies `Honest t`. `run` links every entry of the log to a call of `t.send` with that key. If the key is served and the answer was `.ok true`, `Honest.keeps` says that it is stored. A refusal or an error alone tells nothing: another attempt with the same key may have succeeded.\n\nThe contract promises neither delivery nor progress. It also does not say that each message has its own stored key.',
               'Сравните это со своими заметками. Приложение их не проверяет.\n\nИстория: `run` передаёт тот, кто применяет теорему. Для каждого шага нужны сообщение из очереди и запас в счётчике. Отсюда следуют первые две части для любого транспорта.\n\nФункция ключа: `msgKey` фиксирована, но не описана. У одинаковых сообщений ключи одинаковы. У разных они тоже могут совпасть.\n\nТранспорт: кто использует третью часть, доказывает `Honest t`. `run` связывает каждую запись журнала с вызовом `t.send` для этого ключа. Если ключ поддерживается, а ответ был `.ok true`, то по `Honest.keeps` ключ сохранён. Сам по себе отказ или ошибка ни о чём не говорит: другая попытка с тем же ключом могла быть успешной.\n\nКонтракт не обещает ни доставки, ни продвижения. Не говорит он и о том, что у каждого сообщения свой сохранённый ключ.'),
       proof='''  suffices log.length = n.toNat ∧ n ≤ limit ∧
      (∀ a ∈ log, ∃ m ∈ queue, a.key = msgKey m) ∧
      (∀ a ∈ log, ∃ i, a.answer = t.send i a.key) by
    obtain ⟨size, bound, keys, calls⟩ := this
    refine ⟨size ▸ UInt8.le_iff_toNat_le.mp bound, keys, ?_⟩
    intro law a ha served yes
    obtain ⟨i, call⟩ := calls a ha
    exact law.keeps served (call ▸ yes)
  induction run with
  | start => exact ⟨rfl, UInt8.zero_le, by simp, by simp⟩
  | @attempt log n m _ waiting room ih =>
    obtain ⟨size, _, keys, calls⟩ := ih
    have small := UInt8.lt_iff_toNat_lt.mp room
    have top := limit.toNat_lt
    have next : (n + 1).toNat = n.toNat + 1 := by
      rw [UInt8.toNat_add]
      exact Nat.mod_eq_of_lt (by simp; omega)
    refine ⟨by simp [size, next], ?_, ?_, ?_⟩
    · exact UInt8.le_iff_toNat_le.mpr (by omega)
    · intro a ha
      rcases List.mem_cons.mp ha with rfl | ha
      · exact ⟨m, waiting, rfl⟩
      · exact keys a ha
    · intro a ha
      rcases List.mem_cons.mp ha with rfl | ha
      · exact ⟨n.toNat, rfl⟩
      · exact calls a ha''')

lesson('outbox-cases', t('One example and one gap', 'Один пример и один пробел'), 'where-def forall exists',
       t('A complete audit ends with two finds. One is an example that meets the conditions. The other is a case that the contract leaves open.\n\nBoth transports below are honest. `notebook` accepts small keys, keeps them and refuses the others. `silentLine` serves nothing, stores nothing and always returns an error.\n\nThink of a gap of your own before you answer. Which reasonable expectation would `outboxAudit` not protect?',
         'Полная проверка заканчивается двумя находками. Первая — пример, который удовлетворяет условиям. Вторая — случай, который контракт оставляет открытым.\n\nОба транспорта ниже честные. `notebook` принимает и сохраняет маленькие ключи, а остальные отклоняет. `silentLine` ничего не поддерживает, ничего не сохраняет и всегда возвращает ошибку.\n\nПрежде чем отвечать, придумайте свой пробел. Какое разумное ожидание `outboxAudit` не защищает?'),
       '''def notebook : Transport where
  serves _ := True
  stored k := k < 100
  send _ k := .ok (decide (k < 100))

theorem notebookHonest : Honest notebook :=
  ⟨fun _ yes => by simpa [notebook] using yes⟩

def silentLine : Transport where
  serves _ := False
  stored _ := False
  send _ _ := .error "offline"

theorem silentHonest : Honest silentLine :=
  ⟨fun served _ => served.elim⟩''',
       read(t('What does `silentLine` reveal about the contract?', 'Что показывает `silentLine` о контракте?'),
            t('Check whether `outboxAudit` applies to it.', 'Проверьте, применима ли к нему `outboxAudit`.'),
            t('What can the log contain, and what is stored in the end?', 'Что может быть в журнале и что в итоге сохранено?'),
            option(t('It can be fulfilled without delivering anything.', 'Его можно выполнить, ничего не доставив.'), t('Every attempt fails, and yet all three parts of the conclusion hold.', 'Каждая попытка заканчивается сбоем, и всё же все три части заключения верны.')),
            option(t('It is contradictory.', 'Он противоречив.'), t('The conditions can be met. `notebook` even accepts keys.', 'Условия выполнимы. `notebook` даже принимает ключи.')),
            option(t('It does not apply to transports that fail.', 'Он не относится к транспортам со сбоями.'), t('`Outbox` records every answer, including errors.', '`Outbox` записывает любой ответ, в том числе ошибку.')), key='read',
            last=t('Ask of each part of the conclusion whether a failure could violate it.', 'Для каждой части заключения проверьте, может ли её нарушить сбой.')),
       sort(t('The transport is honest. Which situations does `outboxAudit` exclude?', 'Транспорт честный. Какие ситуации исключает `outboxAudit`?'),
            [t('Excluded', 'Исключено'), t('Remains possible', 'Остаётся возможным')],
            t('Try to derive a contradiction with one of the three parts.', 'Попробуйте получить противоречие с одной из трёх частей.'),
            t('If you find none, try to build such a log with the rules of `Outbox`.', 'Если его нет, попробуйте построить такой журнал по правилам `Outbox`.'),
            t('How large can `limit` be? And which entries does the third part speak about?', 'Насколько большим может быть `limit`? И о каких записях говорит третья часть?'),
            item(t('A served key was accepted but not stored.', 'Поддерживаемый ключ принят, но не сохранён.'), 0, t('This contradicts the third part.', 'Это противоречит третьей части.')),
            item(t('The queue is not empty, but the log is.', 'Очередь не пуста, а журнал пуст.'), 1, t('Nothing obliges the program to begin.', 'Ничто не обязывает программу начать.')),
            item(t('The log has 300 entries.', 'В журнале 300 записей.'), 0, t('`limit` is a byte, so there are at most 255.', '`limit` — байт, поэтому записей не больше 255.')),
            item(t('All attempts are spent on one message.', 'Все попытки ушли на одно сообщение.'), 1, t('The rule does not demand a fair choice.', 'Правило не требует справедливого выбора.')),
            item(t('Two messages share one stored key.', 'У двух сообщений один сохранённый ключ.'), 1, t('The key function may collide.', 'Функция ключа может давать совпадения.'))),
       choose(t('Which additional claim says that the key of every message in the queue occurs in the log?', 'Какое дополнительное утверждение означает, что ключ каждого сообщения из очереди есть в журнале?'),
              t('Start from the queue, not from the log.', 'Начните с очереди, а не с журнала.'),
              t('For each message, look for an entry with its key. One entry may serve several messages.', 'Для каждого сообщения ищите запись с его ключом. Одна запись может подойти нескольким сообщениям.'),
              option('∀ m ∈ queue, ∃ a ∈ log, a.key = msgKey m', t('This is the converse direction. If keys collide, it does not show that every message was sent.', 'Это обратное направление. Если ключи совпадают, отсюда не следует, что отправлялось каждое сообщение.')),
              option('∀ a ∈ log, ∃ m ∈ queue, a.key = msgKey m', t('This is already part of the theorem and holds for an empty log.', 'Это уже есть в теореме и верно для пустого журнала.')),
              option('∃ m ∈ queue, ∀ a ∈ log, a.key = msgKey m', t('This speaks about a single message.', 'Здесь речь об одном-единственном сообщении.')),
              last=t('Which quantifier belongs to the queue, and which to the log? Compare with the second part of the theorem.', 'Какой квантор относится к очереди, а какой — к журналу? Сравните со второй частью теоремы.')),
       independent=True,
       after=t('The contract also covers a run in which all goes well. Take a transport that serves and stores every key and always answers `.ok true`. With the queue `[4]` and the limit one, `start` and a single `attempt` give a log with one accepted key. With `silentLine` the same attempt records an error, and nothing is stored.\n\nYou can now read a contract that spans several definitions. For the next one, take the same route: `#check @name`, `#print`, one row for each obligation, then examples at the edges.\n\nThe most important question remains outside Lean: do these definitions describe the system you care about? Discuss it with the people who know that system.',
               'Под контракт подходит и выполнение, где всё удаётся. Возьмём транспорт, который поддерживает и сохраняет любой ключ и всегда отвечает `.ok true`. Для очереди `[4]` и границы один правило `start` и одно применение `attempt` дают журнал с одним принятым ключом. С `silentLine` та же попытка записывает ошибку, и ничего не сохраняется.\n\nТеперь вы можете прочитать контракт, который состоит из нескольких определений. Со следующим поступайте так же: `#check @name`, `#print`, по строке на каждое обязательство, затем примеры на границах.\n\nСамый важный вопрос остаётся за пределами Lean: описывают ли эти определения нужную вам систему? Обсудите это с теми, кто её знает.'))
