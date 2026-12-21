#!/usr/bin/env python3
from pathlib import Path
import sys
root = Path(sys.argv[1]).resolve()
p = root / 'client/src/state/preferences-atoms.ts'
p.write_text(p.read_text().replace("layout: 'mobile',", "layout: 'desktop',", 1))
p = root / 'client/src/Navigation/AppBar.tsx'
p.write_text(p.read_text().replace("window.location.assign('/console')", "window.location.assign(new URL('console/index.html', document.baseURI).href)", 1))
p = root / 'client/src/state/location-atoms.ts'
s = p.read_text().replace('atomWithLocation()', """atomWithLocation({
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
})""", 1)
p.write_text(s)
p = root / 'client/src/components/Link.tsx'
s = p.read_text().replace('<a href={href}', '<a href={new URL("#" + href, document.baseURI).href}', 1)
p.write_text(s)

# Drafts can be typed during the initial import. Keep submission blocked until
# goals arrive, and keep the usual edit lock while checking a submitted command.
p = root / 'client/src/Masks/Typewriter/CommandInput.tsx'
s = p.read_text()
s = s.replace('  disabled,\n', '  disabled,\n  inputDisabled = disabled,\n', 1)
s = s.replace('  disabled: boolean\n', '  disabled: boolean\n  inputDisabled?: boolean\n', 1)
s = s.replace('        disabled={disabled}', '        disabled={inputDisabled}', 1)
p.write_text(s)
p = root / 'client/src/Masks/Typewriter/TypewriterInput.tsx'
s = p.read_text().replace('const disabled = isFetching || loading || otherGoal', 'const disabled = isFetching || !data || otherGoal', 1)
s = s.replace('      disabled={disabled}', '      disabled={disabled}\n      inputDisabled={otherGoal || (!!data && isFetching)}', 1)
p.write_text(s)

# Browser storage and network behavior differ from Android's permission model.
import json
import re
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
for language, (phone, browser, network, storage) in texts.items():
    p = root / f'client/src/translations/{language}.ts'
    s = p.read_text().replace(phone, browser)
    for key, value in [('network', network), ('storage', storage)]:
        s, count = re.subn(rf"(    {key}:)\s*(?:\"(?:\\.|[^\"])*\"|'(?:\\.|[^'])*'),", lambda m: m[1] + '\n      ' + json.dumps(value, ensure_ascii=False) + ',', s, count=1)
        assert count == 1, f'Missing privacy.{key} in {language}'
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
for language, title in engine_group.items():
    p = root / f'client/src/translations/{language}.ts'
    s, count = re.subn(r"(\n    groups: \{\n(?:      \w+: [^\n]*\n)*?      engine:) '[^'\n]*',",
                       lambda m: m[1] + ' ' + json.dumps(title, ensure_ascii=False) + ',', p.read_text(), count=1)
    assert count == 1, f'Missing about.groups.engine in {language}'
    p.write_text(s)

# The web runtime's own texts (the Copied notice) follow the interface's language
p = root / 'client/src/i18n.ts'
s = p.read_text()
assert s.count('export default i18n') == 1, 'i18n.ts changed'
p.write_text(s.replace('export default i18n', '''/** The interface's language as the document's, for the web runtime's own texts */
function declareLanguage() {
  document.documentElement.lang = i18n.resolvedLanguage ?? i18n.language ?? DEFAULT_LANGUAGE
}
declareLanguage()
i18n.on('languageChanged', declareLanguage)

export default i18n''', 1))

# The web runtime stops Lean on pagehide itself (runtime/api.mjs). A beacon would bypass the page's
# fetch shim and post to the static host.
p = root / 'client/src/state/proof-atoms.ts'
s = p.read_text()
beacon = '''  for (const id of startedInstances) {
    navigator.sendBeacon(`/api/lean/instances/${id}/stop`)
  }
'''
assert s.count(beacon) == 1, 'proof-atoms.ts: the pagehide beacon changed'
p.write_text(s.replace(beacon, ''))

p = root / 'client/src/pages/AboutPage.tsx'
p.write_text(p.read_text().replace('href="/api/notices"', 'href={new URL("notices.txt", document.baseURI).href}'))
