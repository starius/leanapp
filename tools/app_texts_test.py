#!/usr/bin/env python3
"""The app's own texts, its credits and the app's translations of the games, on a device where
the app is installed (see device_test.py), with screenshots in shots/texts-*.png:
  * English: the list of games (no text about the website's server; every cover whole, in its
    own proportions; of the Vector Calculus cover its square chart; in every language every
    game's short text whole, above its cover), no settings page (no menu entry; /preferences opens the games), the About
    page (the app itself first, the parts of the app, the games by their titles as the tiles show
    them, a game's languages of the app's translation in one line, the license texts it opens;
    the old /impressum opens it; JuliaMono from the documentation's copy), the privacy page, the
    Natural Number Game's page and Game Info (who made the game; no browser storage);
  * the Natural Number Game in Spanish (the app's translation): its page with the credits of the
    translation, a world's and a level's introduction, a hint that names the player's own
    hypothesis (`induction n with k ih` in Addition World's first level), the inventory's
    documentation of a tactic and of a theorem, and Spanish among the game's languages;
  * Game Info in German and Russian (the games' own translations) without the browser storage;
  * the app's Russian translations: every game offers Russian; Logic and Knights and Knaves
    (credited as ours, Logic's Game Info without the browser storage), the Set Theory Game (its
    translator, and ours for the texts its translation lacked), and the interface modes' names
    in Russian; Logic's introduction without backslashes shown (also in English);
  * the gaps of the Natural Number Game's translations: all ten languages, the Ukrainian page
    (its translator, and ours for the missing texts) and Game Info, the Italian Game Info; the
    Number Theory Game in Ukrainian (ours); About in Russian (Robo as «Знайка»);
  * the app's Ukrainian translations: every game offers Ukrainian; Logic (credited as ours, its
    Game Info without the browser storage), the Program Verification Game's Game Info without
    the settings page, About (Robo as «Знайко»);
  * the app's Spanish translations: every game offers Spanish; Logic and the Program
    Verification Game as above; the Set Theory Game credits its translator and ours for the
    missing texts.
  * the app's French translations: every game offers French; Logic and the Program
    Verification Game as above.
  * Robo's introduction without its section on the browser's site data, in English, German,
    French, Ukrainian, Italian, Brazilian Portuguese, Chinese and Korean;
  * the app's Italian translations: every game offers Italian; Logic and the Program
    Verification Game as above.
  * the app's Brazilian Portuguese translations: every game offers pt-BR; Logic and the Program
    Verification Game as above.
  * the app's German translations: every game offers German; Logic and the Program
    Verification Game as above.
  * the app's Chinese and Korean translations: every game offers them; Logic and the Program
    Verification Game as above.

  app_texts_test.py [--before] [SERIAL]

--before only takes the English screenshots, for the app before these texts (0.5.0). Prints a
line per check (ok/FAIL); exit 1 if one fails.
"""
import json, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from device_test import DevTools, adb, PKG  # noqa: E402

BEFORE = "--before" in sys.argv
args = [a for a in sys.argv[1:] if a != "--before"]
S = args[0] if args else "127.0.0.1:5555"
NNG = "/g/leanprover-community/nng4"
failures = []


def shot(name):
    Path("shots").mkdir(exist_ok=True)
    png = subprocess.run(["adb", "-s", S, "exec-out", "screencap", "-p"], stdin=subprocess.DEVNULL,
                         capture_output=True).stdout
    Path(f"shots/texts-{'before' if BEFORE else 'after'}-{name}.png").write_bytes(png)


def check(name, ok, detail=""):
    print(f"{'ok' if ok else 'FAIL'} {name}{'' if ok else ': ' + detail[:600]}", flush=True)
    if not ok:
        failures.append(name)


adb(S, "shell", "am", "start", "-n", f"{PKG}/.MainActivity")
time.sleep(5)
dt = DevTools(S)


def js(expr, timeout=600):
    return dt.eval(expr, timeout)


def text():
    return js("document.body.innerText")


def wait_for(needle, timeout=240):
    """Waits until the page shows `needle` (a string); returns the page's text"""
    return js(f"""(async () => {{
      for (let t = 0; t < {timeout * 2}; t++) {{
        if (document.body.innerText.includes({json.dumps(needle)})) return document.body.innerText
        await new Promise(r => setTimeout(r, 500))
      }}
      return 'TIMEOUT ' + document.body.innerText }})()""", timeout + 30)


def goto(path, lang, needle, timeout=240, before=""):
    """Opens `path` with the interface in `lang` (after the statements `before`); returns the
    page's text once it shows `needle`"""
    global dt
    js(f"{before} localStorage.setItem('i18nextLng', {json.dumps(lang)}); location.href = {json.dumps(path)}; true")
    time.sleep(3)
    dt = DevTools(S)
    return wait_for(needle, timeout)


def click(selector_js):
    """Clicks the element the expression finds; False if none"""
    return js(f"(() => {{ const e = {selector_js}; if (!e) return false; e.click(); return true }})()")


def by_title(title):
    return (f"[...document.querySelectorAll('[title]')].find(e => e.getAttribute('title') === "
            f"{json.dumps(title)})")


def by_text(tag, label):
    return (f"[...document.querySelectorAll({json.dumps(tag)})].find(e => e.innerText.trim() === "
            f"{json.dumps(label)})")


def game_info(menu, title, needle):
    """Opens Game Info from the menu (again if the page was still changing); returns the popup's
    text once it shows `needle`, or "" if it does not"""
    for _ in range(3):
        click(by_title(menu))
        t = js(f"""(async () => {{
          for (let t = 0; t < 20; t++) {{
            const e = {by_title(title)}
            if (e) {{ e.click(); break }}
            await new Promise(r => setTimeout(r, 500))
          }}
          for (let t = 0; t < 60; t++) {{
            const d = document.querySelector('dialog[open]')
            if (d && d.innerText.includes({json.dumps(needle)})) return d.innerText
            await new Promise(r => setTimeout(r, 500))
          }}
          return null }})()""", 60)
        if t is not None:
            time.sleep(1)
            return js("document.querySelector('dialog[open]').innerText")
        js("document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape'})); true")
        time.sleep(2)
    return ""


def scroll_chat_down():
    js("[...document.querySelectorAll('*')].filter(e => e.scrollHeight > e.clientHeight + 20)"
       ".forEach(e => e.scrollTop = e.scrollHeight); true")
    time.sleep(1)


def type_command(cmd):
    """Types a command into the level's input and executes it"""
    return js(f"""(async () => {{
      const input = document.querySelector('textarea, input[type=text], [contenteditable=true]')
      if (!input) return 'no input'
      for (let t = 0; t < 600 && (input.disabled || input.readOnly); t++)
        await new Promise(r => setTimeout(r, 500))
      input.focus()
      if (input.isContentEditable) document.execCommand('insertText', false, {json.dumps(cmd)})
      else {{
        Object.getOwnPropertyDescriptor(input.__proto__, 'value').set.call(input, {json.dumps(cmd)})
        input.dispatchEvent(new Event('input', {{bubbles: true}}))
      }}
      await new Promise(r => setTimeout(r, 300))
      const b = [...document.querySelectorAll('button')].find(b => /^(Execute|Ejecutar)$/.test(b.innerText.trim()))
      if (!b) return 'no button'
      b.click()
      return 'ok' }})()""", 400)


# --- English
t = goto("/", "en", "Natural Number Game")
shot("01-games")
check("games: no text about the server's capacity", "capacity" not in t.lower(), t[:400])
if not BEFORE:
    check("games: the About section", "About this app" in t, t[:600])
    # every cover whole, in its own proportions (they are made for the website's tile, 500 px
    # wide; a box of fixed height cut them on a phone)
    covers = js("""(async () => {
      const imgs = [...document.querySelectorAll('article img')]
      await Promise.all(imgs.map(i => i.decode().catch(() => null)))
      return imgs.map(i => { const r = i.getBoundingClientRect()
        return [i.getAttribute('src'), i.naturalWidth, i.naturalHeight, r.width, r.height,
                i.closest('article').getBoundingClientRect().width] }) })()""")
    bad = [c for c in covers if not c[1] or abs(c[4] - c[3] * c[2] / c[1]) > 1 or c[3] > c[5]]
    check("games: every cover whole, in its own proportions", len(covers) >= 11 and not bad,
          str(bad or covers))
    # of the Vector Calculus cover, the app shows the chart (games.json cover_crop)
    vc = [c for c in covers if "vector-calculus" in c[0]]
    check("games: the Vector Calculus cover is its square chart",
          len(vc) == 1 and vc[0][1] == vc[0][2] == 196, str(vc))
    js("document.querySelector('img[src*=\"vector-calculus\"]').scrollIntoView({block: 'center'}); true")
    time.sleep(1)
    shot("01-vector-calculus-cover")
    # every tile's short text whole, above its cover, in every language (clamped to two lines,
    # a longer one showed its third line over the cover)
    for lang in ["en", "de", "es", "fr", "it", "ko", "pt-BR", "ru", "uk", "zh"]:
        goto("/", lang, "Lean Offline")
        bad = js("""(async () => {
          for (let t = 0; t < 60 && document.querySelectorAll('article img').length < 11; t++)
            await new Promise(r => setTimeout(r, 500))
          const arts = [...document.querySelectorAll('article')]
          return [arts.length, arts.map(a => {
            const img = a.querySelector('img'), s = img.parentElement.previousElementSibling
            const clamp = getComputedStyle(s).webkitLineClamp
            return [a.querySelector('a').innerText,
                    s.getBoundingClientRect().bottom - img.getBoundingClientRect().top,
                    s.scrollHeight - s.clientHeight, clamp]
          }).filter(x => x[1] > 0.5 || x[2] > 1 || (x[3] && x[3] !== 'none'))] })()""")
        check(f"{lang}: every game's short text whole, above its cover", bad[0] >= 11 and not bad[1],
              str(bad))
        if lang == "ru":
            js("[...document.querySelectorAll('article')].find(a => a.innerText.includes("
               "'верифицируйте их'))?.scrollIntoView({block: 'center'}); true")
            time.sleep(1)
            shot("01-ru-pvg-tile")
    goto("/", "en", "Lean Offline")
    # no settings page: the menu has no entry for it, and its old address opens the games
    click(by_title("Open menu"))
    time.sleep(1)
    menu = js("[!!document.querySelector('[title=\"About\"]'), !!document.querySelector('[title=\"Preferences\"]')]")
    check("menu: no settings", menu == [True, False], str(menu))
    t = goto("/preferences", "en", "Natural Number Game", 60)
    check("the old settings address opens the games", "Preferences" not in t, t[:300])

if BEFORE:
    t = goto("/impressum", "en", "Impressum", 30)
    shot("02-impressum")
else:
    t = goto("/about", "en", "Packages of the web client")
    shot("02-about")
    for part in ["About Lean Offline", "Natural Number Game", "Kevin Buzzard", "Mathlib", "lean4game",
                 "Marcus Zibrowius", "GMP", "XZ for Java", "JuliaMono", "Dušan Pavlić"]:
        check(f"about: {part}", part in t, t[:300])
    notices = js("fetch('/api/notices').then(async r => [r.status, (await r.text())])")
    check("about: the license texts", notices[0] == 200 and "License texts" in notices[1]
          and "GNU LESSER GENERAL PUBLIC LICENSE" in notices[1] and len(notices[1]) > 300_000,
          f"{notices[0]} {len(notices[1])}")
    check("about: a link to the license texts", js("!!document.querySelector('a[href=\"/api/notices\"]')"))
    # the client's JuliaMono is the documentation's copy, at /__app/ (scripts/apk-inputs.sh)
    font = js("fetch('/__app/JuliaMono-Regular.ttf').then(async r => [r.status, (await r.arrayBuffer()).byteLength])")
    check("JuliaMono: served from the documentation's copy", font[0] == 200 and font[1] > 1_000_000, str(font))
    check("JuliaMono: the client's stylesheet loads it", js("document.fonts.load('16px JuliaMono').then(f => f.length)") >= 1)
    first = js("(() => { const h = document.querySelector('h3'); "
               "return [h?.innerText, h?.nextElementSibling?.innerText] })()")
    # "License: MIT": "Boris Nagaev · MIT" read as if he worked at MIT
    check("about: the app itself first, with its author and license", first[0] == "This app"
          and all(s in (first[1] or "") for s in ["Lean Offline", "Boris Nagaev", "License: MIT"]), str(first))
    check("about: every license named as one", "· Apache-2.0" not in t and "License: Apache-2.0" in t, t[:300])
    # Robo's title is a key of its translations: About shows it as the tiles do
    t = wait_for("Scribble", 60)
    check("about: games by their titles", "Scribble" in t and "[Game]" not in t, t[:300])
    # a game's languages of the app's own translation share one line
    n = t.count("): machine translation by Claude and Codex")
    check("about: one line per game for the app's translations", 0 < n <= 11, f"{n} lines")
    # the credits of Codex's and Astra's translations are names, so a game's languages share a line
    # too, in the interface's language ("Codex and Astra 6.3 Ultra", not "Codex und …")
    for credit, games in [("machine translation by Codex and Astra 6.3 Ultra, technical review by "
                           "Codex and Astra 6.3 Ultra", 1),
                          ("machine translation by Astra 6.3 Ultra, technical review by Codex and Astra 6.3 Ultra", 1),
                          ("machine translation by Astra 6.3, technical review by Codex and Astra 6.3", 3)]:
        check(f"about: one line per game for {credit[:40]}…", t.count(credit) == games,
              f"{t.count(credit)} lines")
    check("about: no credit in another language", "Prüfung" not in t and "техническая" not in t, t[:300])
    t = goto("/impressum", "en", "Packages of the web client", 60)
    check("the old impressum address opens About", "About Lean Offline" in t
          and "Impressum" not in t, t[:300])
t = goto("/privacy", "en", "Privacy", 30)
shot("03-privacy")
if not BEFORE:
    check("privacy: no network", "no permission to use the network" in t, t[:400])
    check("privacy: uninstalling deletes the app's own storage",
          "Uninstalling the app deletes everything in its own storage." in t, t[:600])

t = goto(NNG, "en", "Natural Number Game")
scroll_chat_down()
shot("04-nng-page")
if not BEFORE:
    check("game page: its authors", "Kevin Buzzard" in t and "github.com/leanprover-community/NNG4" in t, t[-600:])
info = game_info("Open menu", "Game Info & Credits", "Credits")
shot("05-nng-info")
check("Game Info: no browser storage", BEFORE or "local browser storage" not in info, info[:800])
if not BEFORE:
    check("Game Info: the game's credits", "Kevin Buzzard" in info and "License: Apache-2.0" in info, info[:600])

if not BEFORE:
    # --- the Natural Number Game in Spanish
    langs = js("fetch('/api/games').then(r => r.json()).then(g => g.find(x => x.repo.toLowerCase() === 'nng4').tile.languages)")
    check("NNG: Spanish among its languages", "es" in langs, str(langs))
    t = goto(NNG, "es", "Juego de los Números Naturales")
    scroll_chat_down()
    shot("10-es-nng-page")
    check("es: the credits of the translation", "Traducción (Español): traducción automática de Claude y Codex, "
          "revisada por Boris Nagaev" in t, t[-800:])
    info = game_info("Abrir menú", "Información del juego y créditos", "Créditos")
    shot("11-es-nng-info")
    check("es: Game Info in Spanish, without the browser storage", "Traducción al español" in info
          and "navegador" not in info, info[:800])
    t = goto(NNG + "/addition", "es", "Mundo de la Suma")
    shot("12-es-world")
    check("es: a world's introduction", "Mundo de la Suma" in t, t[:400])
    # from the start of the level, whatever an earlier run left there
    t = goto(NNG + "/addition/1", "es", "Objetivo", 600, before="""
      const p = JSON.parse(localStorage.getItem('game_progress') || '{"games": {}}')
      for (const [id, g] of Object.entries(p.games))
        if (id.toLowerCase().endsWith('nng4'))
          for (const w of Object.keys(g.data ?? {}))
            if (w.toLowerCase() === 'addition') delete g.data[w][1]
      localStorage.setItem('game_progress', JSON.stringify(p));""")
    shot("13-es-level")
    for cmd in ["induction n with k ih", "rw [add_zero]", "rfl"]:
        r = type_command(cmd)
        check(f"es: execute `{cmd}`", r == "ok", r)
        time.sleep(8)
    t = wait_for("ih : 0 + k = k", 120)
    check("es: the commands' goals", "0 + succ k = succ k" in t and "fallido" not in t, t[-800:])
    scroll_chat_down()
    shot("14-es-hint")
    check("es: a hint with the player's hypothesis", "hipótesis de inducción" in t and "ih : 0 + k = k" in t
          and "«" not in t, t[-800:])
    click(by_title("Abrir Inventario"))
    time.sleep(2)
    click(by_text("button", "Tácticas"))
    time.sleep(1)
    click(by_text("button", "rfl"))
    t = wait_for("Resumen", 30)
    shot("15-es-tactic")
    check("es: a tactic's documentation", "Resumen" in t and "reflexividad" in t, t[-800:])
    click(by_text("button", "Teoremas"))
    time.sleep(1)
    click(by_text("button", "add_zero"))
    time.sleep(3)
    t = text()
    shot("16-es-theorem")
    check("es: a theorem's documentation", "add_zero" in t and "demostración" in t, t[-800:])

    # --- the games' own translations, without the website's section
    goto(NNG, "de", "Zahlenspiele")
    info = game_info("Menü öffnen", "Spielinfo & Credits", "Deutsche Übersetzung")
    shot("20-de-nng-info")
    check("de: Game Info without the browser storage", "Deutsche Übersetzung" in info
          and "Browser" not in info, info[:800])
    goto("/g/djvelleman/stg4", "ru", "Игра по теории множеств")
    info = game_info("Открыть меню", "Информация об игре и авторах", "Перевод на русский")
    shot("21-ru-stg4-info")
    check("ru: Game Info without the browser storage", "Перевод на русский" in info
          and "браузер" not in info, info[:800])

    # --- the app's Russian translations: whole games, and the gaps of a game's own translation
    games = js("fetch('/api/games').then(r => r.json()).then(g => Object.fromEntries("
               "g.map(x => [x.repo.toLowerCase(), x.tile.languages])))")
    check("every game: Russian among its languages", all("ru" in langs for langs in games.values()),
          str({repo: langs for repo, langs in games.items() if "ru" not in langs}))
    ours = "машинный перевод Claude и Codex, проверка: Boris Nagaev"
    t = goto("/g/trequetrum/lean4game-logic", "ru", "Введение в логику на Lean")
    scroll_chat_down()
    shot("22-ru-logic-page")
    check("ru: Logic in Russian, credited as ours", ours in t and "недостающие" not in t, t[-800:])
    # the introduction's last lines end with a backslash (a hard line break), which the
    # template doubles; a doubled one copied into a translation would show
    i = t.find("[ˢʳᶜ]Пример")
    check("ru: Logic's line breaks are not shown as backslashes", i > 0 and "\\" not in t[i - 4:i],
          t[max(0, i - 200):i + 20])
    info = game_info("Открыть меню", "Информация об игре и авторах", "Авторы")
    shot("23-ru-logic-info")
    check("ru: Logic's Game Info without the browser storage", "Авторы" in info
          and "браузер" not in info, info[:800])
    t_en = goto("/g/trequetrum/lean4game-logic", "en", "[ˢʳᶜ]Logic")
    i = t_en.find("[ˢʳᶜ]Logic")
    check("en: nor in the English", i > 0 and "\\" not in t_en[i - 4:i], t_en[max(0, i - 200):i + 20])
    # the Program Verification Game's Game Info names the settings page for its languages, which
    # the app has not: the sentence is removed (app-overrides.json), in English and Russian
    for lang, menu, title, page in [
            ("en", "Open menu", "Game Info & Credits", "Introduction to Program Verification"),
            ("ru", "Открыть меню", "Информация об игре и авторах", "Введение в верификацию программ")]:
        goto("/g/githubavailable/programverificationgame", lang, page)
        info = game_info(menu, title, "CSlib")
        check(f"{lang}: PVG's Game Info without the settings page",
              "CSlib" in info and "Preferences" not in info and "Настройки" not in info, info[:600])
    t = goto("/g/jadabouhawili/knightsandknaves-lean4game", "ru", "Рыцари и лжецы")
    scroll_chat_down()
    shot("24-ru-knk-page")
    check("ru: Knights and Knaves in Russian, credited as ours", ours in t, t[-800:])
    t = goto("/g/djvelleman/stg4", "ru", "Игра по теории множеств")
    scroll_chat_down()
    shot("25-ru-stg4-page")
    check("ru: Set Theory Game: its translator, and ours for the missing texts",
          "Konstantin Belyanin, недостающие тексты: " + ours in t, t[-800:])
    # the interface modes' names in Russian (the client's `masks` texts)
    goto(NNG + "/tutorial/1", "ru", "Цель", 600)
    click(by_title("Выберите интерфейс"))
    t = wait_for("Исходный код", 30)
    shot("26-ru-modes")
    check("ru: the interface modes' names", "Строчный режим" in t and "Исходный код" in t, t[-600:])

    # --- the gaps of the Natural Number Game's translations, and Number Theory in Ukrainian
    check("NNG: all ten languages", sorted(games["nng4"]) == sorted(
        ["en", "de", "es", "fr", "it", "ko", "pt-BR", "ru", "uk", "zh"]), str(games["nng4"]))
    check("Number Theory: Ukrainian", "uk" in games["numbertheorygame"],
          str(games["numbertheorygame"]))
    t = goto(NNG, "uk", "Гра «Натуральні числа»")
    scroll_chat_down()
    shot("27-uk-nng-page")
    check("uk: NNG: its translator, and ours for the missing texts", "Andrii Kurdiumov, відсутні тексти: "
          "машинний переклад Claude і Codex, перевірка: Boris Nagaev" in t, t[-800:])
    info = game_info("Відкрити меню", "Інформація про гру та авторів", "Український переклад")
    shot("28-uk-nng-info")
    check("uk: NNG's Game Info translated anew, without the browser storage", "Український переклад" in info
          and "браузер" not in info, info[:800])
    goto(NNG, "it", "Il Gioco dei Numeri Naturali")
    info = game_info("Apri menu", "Info sul gioco & Riconoscimenti", "Traduzione italiana")
    shot("29-it-nng-info")
    check("it: NNG's Game Info translated anew, without the browser storage", "Testi mancanti" in info
          and "browser" not in info, info[:800])
    t = goto("/g/k88-b/numbertheorygame", "uk", "Гра з теорії чисел")
    scroll_chat_down()
    shot("30-uk-ntg-page")
    check("uk: Number Theory in Ukrainian, credited as ours",
          "машинний переклад Claude і Codex, перевірка: Boris Nagaev" in t and "відсутні" not in t, t[-800:])
    t = goto("/about", "ru", "Знайка", 60)
    shot("31-ru-about")
    check("ru: About: Robo by its Russian title", "Знайка" in t and "[Game]" not in t, t[:300])
    check("ru: About: licenses named as such", "Лицензия: MIT" in t and "· MIT" not in t, t[:300])

    # --- the app's Ukrainian translations: every game
    games = js("fetch('/api/games').then(r => r.json()).then(g => Object.fromEntries("
               "g.map(x => [x.repo.toLowerCase(), x.tile.languages])))")
    check("every game: Ukrainian among its languages", all("uk" in langs for langs in games.values()),
          str({repo: langs for repo, langs in games.items() if "uk" not in langs}))
    ours_uk = "машинний переклад Claude і Codex, перевірка: Boris Nagaev"
    t = goto("/g/trequetrum/lean4game-logic", "uk", "Вступ до логіки на Lean")
    scroll_chat_down()
    shot("32-uk-logic-page")
    check("uk: Logic in Ukrainian, credited as ours", ours_uk in t and "відсутні" not in t, t[-800:])
    info = game_info("Відкрити меню", "Інформація про гру та авторів", "Автори")
    check("uk: Logic's Game Info without the browser storage", "Автори" in info
          and "браузер" not in info, info[:800])
    goto("/g/githubavailable/programverificationgame", "uk", "Вступ до верифікації програм")
    info = game_info("Відкрити меню", "Інформація про гру та авторів", "CSlib")
    shot("33-uk-pvg-info")
    check("uk: PVG's Game Info without the settings page", "CSlib" in info and "Уподобання" not in info,
          info[:600])
    t = goto("/about", "uk", "Знайко", 60)
    check("uk: About: Robo by its Ukrainian title", "Знайко" in t and "[Game]" not in t, t[:300])

    # --- the app's Spanish translations: every game
    check("every game: Spanish among its languages", all("es" in langs for langs in games.values()),
          str({repo: langs for repo, langs in games.items() if "es" not in langs}))
    ours_es = "traducción automática de Claude y Codex, revisada por Boris Nagaev"
    t = goto("/g/trequetrum/lean4game-logic", "es", "Introducción a la lógica con Lean")
    scroll_chat_down()
    shot("34-es-logic-page")
    check("es: Logic in Spanish, credited as ours", ours_es in t and "textos que faltaban" not in t,
          t[-800:])
    info = game_info("Abrir menú", "Información del juego y créditos", "Créditos")
    check("es: Logic's Game Info without the browser storage", "Créditos" in info
          and "navegador" not in info, info[:800])
    t = goto("/g/djvelleman/stg4", "es", "Miguel Marco")
    check("es: Set Theory: its translator, and ours for the missing texts",
          "Miguel Marco" in t and "textos que faltaban: " + ours_es in t, t[-800:])
    goto("/g/githubavailable/programverificationgame", "es", "Introducción a la verificación de programas")
    info = game_info("Abrir menú", "Información del juego y créditos", "CSlib")
    shot("35-es-pvg-info")
    check("es: PVG's Game Info without the settings page", "CSlib" in info and "Preferencias" not in info,
          info[:600])

    # --- the app's French translations: every game
    check("every game: French among its languages", all("fr" in langs for langs in games.values()),
          str({repo: langs for repo, langs in games.items() if "fr" not in langs}))
    ours_fr = "traduction automatique par Claude et Codex, relue par Boris Nagaev"
    t = goto("/g/trequetrum/lean4game-logic", "fr", "Introduction à la logique avec Lean")
    scroll_chat_down()
    shot("36-fr-logic-page")
    check("fr: Logic in French, credited as ours", ours_fr in t and "textes manquants" not in t,
          t[-800:])
    info = game_info("Ouvrir le menu", "Infos du jeu et crédits", "Crédits")
    check("fr: Logic's Game Info without the browser storage", "Crédits" in info
          and "navigateur" not in info, info[:800])
    goto("/g/githubavailable/programverificationgame", "fr", "Introduction à la vérification de programmes")
    info = game_info("Ouvrir le menu", "Infos du jeu et crédits", "CSlib")
    shot("37-fr-pvg-info")
    check("fr: PVG's Game Info without the settings page", "CSlib" in info and "Préférences" not in info,
          info[:600])

    # --- Robo's introduction: without its section on the browser's site data
    for lang, needle, words in [("en", "If you want to take the game seriously", ["browser", "site data"]),
                                ("de", "Wenn du ernsthaft spielen möchtest", ["Browser", "site data"]),
                                ("fr", "Règles du jeu", ["navigateur", "données de site"]),
                                ("uk", "Правила гри", ["браузер"]),
                                ("it", "Regole del gioco", ["browser"]),
                                ("pt-BR", "Regras do jogo", ["navegador", "dados de sites"]),
                                ("zh", "游戏规则", ["浏览器"]),
                                ("ko", "게임 규칙", ["브라우저", "사이트 데이터"])]:
        t = goto("/g/hhu-adam/robo", lang, needle)
        check(f"{lang}: Robo's introduction without the browser storage",
              needle in t and not any(w in t for w in words), t[:800])

    # --- the app's Italian translations: every game
    check("every game: Italian among its languages", all("it" in langs for langs in games.values()),
          str({repo: langs for repo, langs in games.items() if "it" not in langs}))
    ours_it = "traduzione automatica di Claude e Codex, rivista da Boris Nagaev"
    t = goto("/g/trequetrum/lean4game-logic", "it", "Introduzione alla logica con Lean")
    scroll_chat_down()
    shot("38-it-logic-page")
    check("it: Logic in Italian, credited as ours", ours_it in t and "testi mancanti" not in t,
          t[-800:])
    info = game_info("Apri menu", "Info sul gioco & Riconoscimenti", "Traduzione italiana")
    check("it: Logic's Game Info without the browser storage", "Traduzione italiana" in info
          and "browser" not in info, info[:800])
    goto("/g/githubavailable/programverificationgame", "it", "Introduzione alla verifica dei programmi")
    info = game_info("Apri menu", "Info sul gioco & Riconoscimenti", "CSlib")
    shot("39-it-pvg-info")
    check("it: PVG's Game Info without the settings page", "CSlib" in info and "Preferenze" not in info,
          info[:600])

    # --- the app's Brazilian Portuguese translations: every game
    check("every game: Brazilian Portuguese among its languages",
          all("pt-BR" in langs for langs in games.values()),
          str({repo: langs for repo, langs in games.items() if "pt-BR" not in langs}))
    ours_pt = "tradução automática de Claude e Codex, revisada por Boris Nagaev"
    t = goto("/g/trequetrum/lean4game-logic", "pt-BR", "Introdução à lógica com Lean")
    scroll_chat_down()
    shot("40-pt-logic-page")
    check("pt-BR: Logic in Portuguese, credited as ours", ours_pt in t and "textos que faltavam" not in t,
          t[-800:])
    info = game_info("Abrir menu", "Informações do jogo e créditos", "Tradução para português brasileiro")
    check("pt-BR: Logic's Game Info without the browser storage",
          "Tradução para português brasileiro" in info and "navegador" not in info, info[:800])
    goto("/g/githubavailable/programverificationgame", "pt-BR", "Introdução à verificação de programas")
    info = game_info("Abrir menu", "Informações do jogo e créditos", "CSlib")
    shot("41-pt-pvg-info")
    check("pt-BR: PVG's Game Info without the settings page", "CSlib" in info and "Preferências" not in info,
          info[:600])

    # --- the app's German translations: every game
    check("every game: German among its languages",
          all("de" in langs for langs in games.values()),
          str({repo: langs for repo, langs in games.items() if "de" not in langs}))
    ours_de = "maschinelle Übersetzung von Claude und Codex, geprüft von Boris Nagaev"
    t = goto("/g/trequetrum/lean4game-logic", "de", "Eine Einführung in die Logik mit Lean")
    scroll_chat_down()
    shot("42-de-logic-page")
    check("de: Logic in German, credited as ours", ours_de in t and "fehlende Texte" not in t,
          t[-800:])
    info = game_info("Menü öffnen", "Spielinfo & Credits", "Deutsche Übersetzung")
    check("de: Logic's Game Info without the browser storage",
          "Deutsche Übersetzung" in info and "Browser" not in info, info[:800])
    goto("/g/githubavailable/programverificationgame", "de", "Einführung in die Programmverifikation")
    info = game_info("Menü öffnen", "Spielinfo & Credits", "CSlib")
    shot("43-de-pvg-info")
    check("de: PVG's Game Info without the settings page", "CSlib" in info and "Einstellungen" not in info,
          info[:600])

    # --- the app's Chinese and Korean translations: every game
    for lng, ours, logic, credit, browser, pvg, prefs, menu, info_title, n in [
            ("zh", "Claude和Codex 机器翻译，Boris Nagaev 审校", "Lean 逻辑入门", "简体中文翻译", "浏览器",
             "程序验证入门", "偏好设置", "打开菜单", "游戏信息和致谢", 44),
            ("ko", "Claude 및 Codex의 기계 번역, Boris Nagaev 검토", "Lean으로 배우는 논리 입문", "한국어 번역", "브라우저",
             "프로그램 검증 입문", "기본 설정", "메뉴 열기", "게임 정보 및 제작자 명단", 46)]:
        check(f"every game: {lng} among its languages",
              all(lng in langs for langs in games.values()),
              str({repo: langs for repo, langs in games.items() if lng not in langs}))
        t = goto("/g/trequetrum/lean4game-logic", lng, logic)
        scroll_chat_down()
        shot(f"{n}-{lng}-logic-page")
        check(f"{lng}: Logic in its language, credited as ours", ours in t, t[-800:])
        info = game_info(menu, info_title, credit)
        check(f"{lng}: Logic's Game Info without the browser storage",
              credit in info and browser not in info, info[:800])
        goto("/g/githubavailable/programverificationgame", lng, pvg)
        info = game_info(menu, info_title, "CSlib")
        shot(f"{n + 1}-{lng}-pvg-info")
        check(f"{lng}: PVG's Game Info without the settings page", "CSlib" in info and prefs not in info,
              info[:600])

js("localStorage.setItem('i18nextLng', 'en'); true")
print(f"{len(failures)} failed: {failures}" if failures else "all ok")
sys.exit(1 if failures else 0)
