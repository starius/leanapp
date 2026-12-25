"""Helpers for writing bilingual reading lessons; see course.py.

A course is a sequence of worlds. A world has chapters and a chapter has
lessons. Notebooks refer to lesson and exercise identifiers, so keep them.
"""
WORLDS = []
CHAPTERS = []
INVENTORY = []
COMPANION = []
# Excerpts in the notation of other libraries: shown, but outside the `import Std` companion.
EXTERNAL = {}


def t(en, ru):
    return dict(en=en, ru=ru)


def world(key, title, summary, optional=False):
    row = dict(id=key, title=title, summary=summary)
    if optional:
        row['optional'] = True
    WORLDS.append(row)


def chapter(key, title, summary, icon, optional=False):
    row = dict(id=key, world=WORLDS[-1]['id'], title=title, summary=summary, icon=icon, lessons=[])
    if optional:
        row['optional'] = True
    CHAPTERS.append(row)


def term(key, symbol, title, meaning, example, explanation):
    INVENTORY.append(dict(id=key, symbol=symbol, title=title, short=meaning,
                          body=meaning, example=example, explanation=explanation))


def label(value):
    """Code, symbols and names are the same in every language."""
    return t(value, value) if isinstance(value, str) else value


def option(text, feedback):
    return dict(text=label(text), feedback=feedback)


def read(question, idea, step, right, wrong, other, key='read', last=None):
    return dict(id=key, kind='choice', direction='interpret', question=question,
                options=[right, wrong, other], correct=0, hints=[idea, step, last or right['feedback']])


def choose(question, idea, step, right, wrong, other, key='choose-code', last=None):
    answer = right['text']['en']
    return dict(id=key, kind='code-choice', direction='compose', question=question,
                options=[right, wrong, other], correct=0, hints=[
                    idea, step, last or t(f'Choose this form.\n`{answer}`', f'Подходит такая запись.\n`{answer}`')])


def fill(question, template, answer, idea, step, feedback, palette=(), key='fill'):
    return dict(id=key, kind='fill', direction='complete', question=question,
                template=template, accepted=[answer], palette=list(palette), feedback=feedback,
                incorrect=step, hints=[idea, step, t(f'Enter `{answer}`.', f'Впишите `{answer}`.')])


def item(text, group, feedback):
    return dict(text=label(text), group=group, feedback=feedback)


def sort(question, groups, idea, step, last, *items, key='sort'):
    """Put every item into one of the groups. Items name their group by its number."""
    return dict(id=key, kind='sort', direction='classify', question=question,
                groups=[label(g) for g in groups], items=list(items), hints=[idea, step, last])


def table(head, *rows):
    return dict(head=[label(h) for h in head], rows=[[label(c) for c in row] for row in rows])


def lesson(key, title, terms, body, code, *exercises, visual=None, table=None, after=None,
           proof='', check='', independent=False, goal=False, external=False):
    """Add a lesson. The reader shows `after` and `proof` once the last question is answered."""
    row = dict(id=key, title=title, terms=terms.split(), body=body, code=code,
               exercises=list(exercises), visual=visual)
    if table:
        row['table'] = table
    if after:
        row['after'] = after
    if proof:
        row['proof'] = proof
    if independent:
        row['independent'] = True
    if external:
        EXTERNAL[key] = code
    CHAPTERS[-1]['lessons'].append(row)
    source = '\n'.join('-- ' + line for line in code.splitlines()) if goal or external else code
    if proof:
        source += '\n' + proof
    # Module imports must precede the namespace. The showcase uses the same import.
    source = source.removeprefix('import Std\n')
    COMPANION.append(f'-- {key}\n{source}\n{check}'.strip())
