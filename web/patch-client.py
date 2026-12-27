#!/usr/bin/env python3
"""Adapt the Android client's source (client/*.patch applied) to the desktop web edition.

Each replacement must match exactly once, or find its result already there: an upstream or
client-patch change that moves a target fails the build rather than silently shipping, e.g., the
mobile layout or root-absolute links.

  patch-client.py CLIENT [--ios]

--ios: for the iPhone version (ios/), whose pages are the web edition's in the app's own web view:
the phone's layout and texts stay, except for what the texts say about Android.
"""
from pathlib import Path
import json
import re
import sys
root = Path(sys.argv[1]).resolve()
ios = sys.argv[2:] == ['--ios']

def patch(path, old, new):
    """Replaces `old`, which must occur once, unless the file holds `new` once and no `old` outside
    it (some replacements contain their target); a mix of both, or either twice, fails."""
    p = root / 'client/src' / path
    s = p.read_text()
    results, matches = s.count(new), s.replace(new, '\0').count(old)
    if results == 1 and matches == 0: return
    if results: sys.exit(f'{path}: {results} results and {matches} other matches for {old!r}')
    if matches != 1: sys.exit(f'{path}: {matches} matches instead of one for {old!r}')
    p.write_text(s.replace(old, new))

if not ios:
    patch('state/preferences-atoms.ts', "layout: 'mobile',", "layout: 'desktop',")
patch('state/console.ts', "window.location.assign('/console')", "window.location.assign(new URL('console/index.html', document.baseURI).href)")
patch('state/console.ts', "const SESSIONS_URL = '/console-sessions.js'", "const SESSIONS_URL = new URL('console-sessions.js', document.baseURI).href")
patch('state/console.ts', "const LEVELS_URL = '/console-levels/'", "const LEVELS_URL = new URL('console-levels/', document.baseURI).href")
patch('LandingPage/LandingPage.tsx', "'/reading/index.html?lang='", "new URL('reading/index.html', document.baseURI).href + '?lang='")
patch('state/reader-progress.ts', "const READER_URL = '/reading/'", "const READER_URL = new URL('reading/', document.baseURI).href")
patch('ErrorPage/ErrorMessage.tsx', 'src="/RoboSurprised.png"', 'src="./RoboSurprised.png"')
patch('state/location-atoms.ts', 'atomWithLocation()', """atomWithLocation({
  getLocation: () => ({ pathname: window.location.hash.slice(1) || '/', hash: '', searchParams: new URLSearchParams() }),
  applyLocation: (location, options) => {
    const url = new URL(window.location.href)
    url.hash = location.pathname || '/'
    window.history[options?.replace ? 'replaceState' : 'pushState'](null, '', url)
  },
  subscribe: callback => {
    window.addEventListener('popstate', callback)
    window.addEventListener('hashchange', callback)
    return () => {
      window.removeEventListener('popstate', callback)
      window.removeEventListener('hashchange', callback)
    }
  },
})""")
patch('components/Link.tsx', '<a href={href}', '<a href={new URL("#" + href, document.baseURI).href}')

# Drafts can be typed during the initial import. Keep submission blocked until
# goals arrive, and keep the usual edit lock while checking a submitted command.
patch('Masks/Typewriter/CommandInput.tsx', '  disabled,\n', '  disabled,\n  inputDisabled = disabled,\n')
patch('Masks/Typewriter/CommandInput.tsx', '  disabled: boolean\n', '  disabled: boolean\n  inputDisabled?: boolean\n')
# the textarea's; the submit button keeps `disabled`
patch('Masks/Typewriter/CommandInput.tsx', '        value={value}\n        disabled={disabled}', '        value={value}\n        disabled={inputDisabled}')
patch('Masks/Typewriter/TypewriterInput.tsx', 'const disabled = isFetching || loading || otherGoal', 'const disabled = isFetching || !data || otherGoal')
patch('Masks/Typewriter/TypewriterInput.tsx', '      disabled={disabled}\n', '      disabled={disabled}\n      inputDisabled={otherGoal || (!!data && isFetching)}\n')

# Browser storage and network behavior differ from Android's permission model.
texts = {
    'en': ('on your phone', 'in your browser', 'Proofs are checked in your browser. The application loads its static files from the host; it sends no proofs to a checking service.', 'Progress and console history are stored in this browser. Clearing site data deletes them. Export progress to keep a backup.'),
    'de': ('auf deinem Handy', 'in deinem Browser', 'Beweise werden in deinem Browser geprüft. Die Anwendung lädt statische Dateien vom Host und sendet keine Beweise an einen Prüfdienst.', 'Spielstände und Konsolenverlauf werden in diesem Browser gespeichert. Das Löschen der Websitedaten entfernt sie. Exportiere deinen Spielstand als Sicherung.'),
    'es': ('en tu teléfono', 'en tu navegador', 'Las demostraciones se comprueban en tu navegador. La aplicación carga archivos estáticos del servidor y no envía demostraciones a un servicio de comprobación.', 'El progreso y el historial de la consola se guardan en este navegador. Al borrar los datos del sitio se eliminan. Exporta el progreso para conservar una copia.'),
    'fr': ('sur votre téléphone', 'dans votre navigateur', 'Les preuves sont vérifiées dans votre navigateur. L’application charge des fichiers statiques depuis son hébergeur et n’envoie aucune preuve à un service de vérification.', 'La progression et l’historique de la console sont conservés dans ce navigateur. Effacer les données du site les supprime. Exportez votre progression pour en garder une copie.'),
    'it': ('sul tuo telefono', 'nel tuo browser', 'Le dimostrazioni vengono verificate nel browser. L’applicazione carica file statici dal sito e non invia dimostrazioni a un servizio di verifica.', 'I progressi e la cronologia della console sono salvati in questo browser. Cancellando i dati del sito vengono eliminati. Esporta i progressi per conservarne una copia.'),
    'ko': ('휴대전화에서', '브라우저에서', '증명은 브라우저에서 확인됩니다. 앱은 호스트에서 정적 파일을 불러오며 증명을 외부 검사 서비스로 보내지 않습니다.', '진행 상황과 콘솔 기록은 이 브라우저에 저장됩니다. 사이트 데이터를 지우면 삭제됩니다. 진행 상황을 내보내 백업하세요.'),
    'pt-BR': ('no seu celular', 'no seu navegador', 'As provas são verificadas no navegador. O aplicativo carrega arquivos estáticos do site e não envia provas a um serviço de verificação.', 'O progresso e o histórico do console ficam neste navegador. Limpar os dados do site os apaga. Exporte o progresso para guardar uma cópia.'),
    'ru': ('на вашем телефоне', 'в вашем браузере', 'Доказательства проверяются в браузере. Приложение загружает статические файлы с сайта и не отправляет доказательства на сервер проверки.', 'Прогресс и история консоли хранятся в этом браузере. Очистка данных сайта удаляет их. Экспортируйте прогресс для резервного копирования.'),
    'uk': ('на вашому телефоні', 'у вашому браузері', 'Доведення перевіряються у браузері. Застосунок завантажує статичні файли із сайту й не надсилає доведення на сервер перевірки.', 'Прогрес та історія консолі зберігаються в цьому браузері. Очищення даних сайту видаляє їх. Експортуйте прогрес для резервного копіювання.'),
    'zh': ('在你的手机上', '在你的浏览器中', '证明在浏览器中检查。应用从托管站点加载静态文件，不会将证明发送到外部检查服务。', '进度和控制台历史保存在此浏览器中。清除网站数据会删除它们。请导出进度以保留备份。'),
}
# the iPhone's: no permission is needed for the network there, and Android's log is not mentioned
ios_texts = {
    'en': ('Lean Offline works without an internet connection and sends nothing anywhere.', 'It keeps on this device, in its own storage: your progress in the games, your settings, and the commands, answers and history of the Lean console. Deleting the app deletes all of it. Export your progress to keep a backup.'),
    'de': ('Lean Offline funktioniert ohne Internetverbindung und sendet nichts.', 'Die App speichert auf diesem Gerät, in ihrem eigenen Speicher: deinen Spielstand, deine Einstellungen sowie die Befehle, Antworten und den Verlauf der Lean-Konsole. Wenn du die App löschst, wird all das gelöscht. Exportiere deinen Spielstand als Sicherung.'),
    'es': ('Lean Offline funciona sin conexión a internet y no envía nada a ningún sitio.', 'Guarda en este dispositivo, en su propio almacenamiento: tu progreso en los juegos, tus ajustes y los comandos, las respuestas y el historial de la consola de Lean. Al eliminar la aplicación se borra todo. Exporta tu progreso para conservar una copia.'),
    'fr': ("Lean Offline fonctionne sans connexion internet et n'envoie rien nulle part.", "Elle conserve sur cet appareil, dans son propre stockage : votre progression dans les jeux, vos réglages, ainsi que les commandes, les réponses et l'historique de la console Lean. Supprimer l'application efface tout cela. Exportez votre progression pour en garder une copie."),
    'it': ('Lean Offline funziona senza connessione a internet e non invia nulla.', "Conserva su questo dispositivo, nella propria memoria: i tuoi progressi nei giochi, le tue impostazioni e i comandi, le risposte e la cronologia della console di Lean. Eliminando l'app viene cancellato tutto. Esporta i tuoi progressi per conservarne una copia."),
    'ko': ('Lean Offline은 인터넷 연결 없이 작동하며, 어디로도 아무것도 보내지 않습니다.', '앱은 이 기기의 자체 저장 공간에 게임 진도, 설정, 그리고 Lean 콘솔의 명령, 응답, 기록을 보관합니다. 앱을 삭제하면 이 모든 내용이 지워집니다. 진도를 내보내 백업해 두세요.'),
    'pt-BR': ('O Lean Offline funciona sem conexão com a internet e não envia nada para lugar nenhum.', 'Ele guarda neste dispositivo, em seu próprio armazenamento: seu progresso nos jogos, suas configurações e os comandos, as respostas e o histórico do console do Lean. Apagar o aplicativo apaga tudo isso. Exporte seu progresso para guardar uma cópia.'),
    'ru': ('Lean Offline работает без подключения к интернету и ничего никуда не отправляет.', 'Приложение хранит на этом устройстве, в собственном хранилище: ваш прогресс в играх, ваши настройки, а также команды, ответы и историю консоли Lean. При удалении приложения всё это удаляется. Экспортируйте прогресс, чтобы сохранить резервную копию.'),
    'uk': ('Lean Offline працює без підключення до інтернету й нічого нікуди не надсилає.', 'Застосунок зберігає на цьому пристрої, у власному сховищі: ваш прогрес в іграх, ваші налаштування, а також команди, відповіді та історію консолі Lean. Якщо видалити застосунок, усе це буде видалено. Експортуйте прогрес, щоб зберегти резервну копію.'),
    'zh': ('Lean Offline 无需联网即可工作，也不会向任何地方发送任何内容。', '它在本设备上、自己的存储空间中保存：你在游戏中的进度、你的设置，以及 Lean 控制台的命令、回答和历史记录。删除应用会删除所有这些内容。请导出进度以保留备份。'),
}
for language, (phone, browser, network, storage) in texts.items():
    p = root / f'client/src/translations/{language}.ts'
    s = p.read_text()
    if ios:
        network, storage = ios_texts[language]
    else:
        # every mention of the phone, unless an earlier run replaced them
        if phone not in s and json.dumps(network, ensure_ascii=False) not in s: sys.exit(f'{language}: {phone!r} is missing')
        s = s.replace(phone, browser)
    for key, value in [('network', network), ('storage', storage)]:
        text = re.compile(rf"(    {key}:)\s*(?:\"(?:\\.|[^\"])*\"|'(?:\\.|[^'])*'),")
        if len(text.findall(s)) != 1: sys.exit(f'{language}: {len(text.findall(s))} privacy.{key} texts instead of one')
        s = text.sub(lambda m: m[1] + '\n      ' + json.dumps(value, ensure_ascii=False) + ',', s)
    p.write_text(s)

# The About page's "engine" group: in the browser, Lean, GMP and libuv are compiled to
# WebAssembly and run by Emscripten's runtime, not native libraries
engine_group = {
    'en': 'WebAssembly runtime and libraries',
    'de': 'WebAssembly-Laufzeitumgebung und Bibliotheken',
    'es': 'Entorno de ejecución WebAssembly y bibliotecas',
    'fr': 'Environnement d’exécution WebAssembly et bibliothèques',
    'it': 'Runtime WebAssembly e librerie',
    'ko': 'WebAssembly 런타임과 라이브러리',
    'pt-BR': 'Ambiente de execução WebAssembly e bibliotecas',
    'ru': 'Среда выполнения WebAssembly и библиотеки',
    'uk': 'Середовище виконання WebAssembly та бібліотеки',
    'zh': 'WebAssembly 运行时和库',
}
# the client's single-quoted heading, or the JSON string of an earlier run
engine_heading = re.compile(r"""(\n    groups: \{\n(?:      \w+: [^\n]*\n)*?      engine:) (?:'[^'\n]*'|"(?:\\.|[^"\\\n])*"),""")
for language, title in ({} if ios else engine_group).items():
    p = root / f'client/src/translations/{language}.ts'
    s = p.read_text()
    if len(engine_heading.findall(s)) != 1: sys.exit(f'{language}: {len(engine_heading.findall(s))} about.groups.engine headings instead of one')
    p.write_text(engine_heading.sub(lambda m: m[1] + ' ' + json.dumps(title, ensure_ascii=False) + ',', s))

# The web runtime's own texts (the Copied notice) follow the interface's language
patch('i18n.ts', 'export default i18n', '''/** The interface's language as the document's, for the web runtime's own texts */
function declareLanguage() {
  document.documentElement.lang = i18n.resolvedLanguage ?? i18n.language ?? DEFAULT_LANGUAGE
}
declareLanguage()
i18n.on('languageChanged', declareLanguage)

export default i18n''')

# The web runtime stops Lean on pagehide itself (runtime/api.mjs). A beacon would bypass the page's
# fetch shim and post to the static host.
patch('state/proof-atoms.ts', '''  for (const id of startedInstances) {
    navigator.sendBeacon(`/api/lean/instances/${id}/stop`)
  }
''', '  // the web runtime stops Lean itself (web/runtime/api.mjs)\n')

# Images are files of this page's release: their URLs come from the page's own manifest (boot.mjs),
# not from the service worker, which may restart with a newer one.
patch('utils/fetch.ts', """/** The URL of the game data `path` of the game `gameId`, which is `g/owner/repo` */""", """/** A bundled image's URL from the page's own manifest (the web edition's boot.mjs) */
export function staticUrl(url: string): string {
  const resolve = (globalThis as unknown as { leanOfflineStaticUrl?: (url: string) => string }).leanOfflineStaticUrl
  return resolve ? resolve(url) : url
}

/** The URL of the game data `path` of the game `gameId`, which is `g/owner/repo` */""")
patch('components/WorldImage.tsx', "import { gameDataUrl } from '../utils/fetch'", "import { gameDataUrl, staticUrl } from '../utils/fetch'")
patch('components/WorldImage.tsx', 'src={gameDataUrl(gameId, image)}', 'src={staticUrl(gameDataUrl(gameId, image))}')
patch('LandingPage/GameTile.tsx', "import { gamePath } from '../state/location-atoms'\n", "import { gamePath } from '../state/location-atoms'\nimport { staticUrl } from '../utils/fetch'\n")
patch('LandingPage/GameTile.tsx', 'src={`/api/data/${game}/${tile.image}`}', 'src={staticUrl(`/api/data/${game}/${tile.image}`)}')
patch('components/Markdown.tsx', "import { closeFences } from '../utils/close-fences'\n", "import { closeFences } from '../utils/close-fences'\nimport { staticUrl } from '../utils/fetch'\n")
patch('components/Markdown.tsx', '? `/api/data/${game}/${url}`', '? staticUrl(`/api/data/${game}/${url}`)')

# with the bundle's content version (boot.mjs), as the runtime's own requests
patch('pages/AboutPage.tsx', 'href="/api/notices"', 'href={new URL("notices.txt?v=" + (document.documentElement.dataset.contentVersion ?? ""), document.baseURI).href}')
