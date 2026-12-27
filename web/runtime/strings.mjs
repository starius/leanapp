// The web runtime's own texts, the same as Android's (android/app/src/main/res/values*/strings.xml:
// check_stopped, copied, and for the iPhone preparing_title; web/tests/strings_test.py keeps them equal)
export const STRINGS = {
  en: {
    checkStopped: 'Lean stopped checking the proof at this command or an earlier one without giving a reason, so the proof is not accepted.',
    copied: 'Copied',
    preparing: 'Preparing the Lean libraries…',
  },
  de: {
    checkStopped: 'Lean hat die Prüfung des Beweises bei diesem oder einem früheren Befehl ohne Angabe eines Grundes abgebrochen, daher wird der Beweis nicht akzeptiert.',
    copied: 'Kopiert',
    preparing: 'Lean-Bibliotheken werden vorbereitet…',
  },
  es: {
    checkStopped: 'Lean dejó de comprobar la demostración en este comando o en uno anterior sin indicar el motivo, así que la demostración no se acepta.',
    copied: 'Copiado',
    preparing: 'Preparando las bibliotecas de Lean…',
  },
  fr: {
    checkStopped: 'Lean a arrêté de vérifier la preuve à cette commande ou à une commande précédente sans en indiquer la raison : la preuve n\'est donc pas acceptée.',
    copied: 'Copié',
    preparing: 'Préparation des bibliothèques Lean…',
  },
  it: {
    checkStopped: 'Lean ha interrotto la verifica della dimostrazione a questo comando o a uno precedente senza indicarne il motivo, quindi la dimostrazione non è accettata.',
    copied: 'Copiato',
    preparing: 'Preparazione delle librerie Lean…',
  },
  ko: {
    checkStopped: 'Lean이 이유를 알리지 않고 이 명령 또는 그 이전 명령에서 증명 검사를 멈췄으므로 증명이 인정되지 않습니다.',
    copied: '복사됨',
    preparing: 'Lean 라이브러리를 준비하는 중…',
  },
  'pt-BR': {
    checkStopped: 'O Lean parou de verificar a prova neste comando ou em um anterior sem informar o motivo, então a prova não é aceita.',
    copied: 'Copiado',
    preparing: 'Preparando as bibliotecas do Lean…',
  },
  ru: {
    checkStopped: 'Lean прекратил проверку доказательства на этой или одной из предыдущих команд, не указав причину, поэтому доказательство не принято.',
    copied: 'Скопировано',
    preparing: 'Подготовка библиотек Lean…',
  },
  uk: {
    checkStopped: 'Lean припинив перевірку доведення на цій або одній із попередніх команд, не вказавши причини, тому доведення не прийнято.',
    copied: 'Скопійовано',
    preparing: 'Підготовка бібліотек Lean…',
  },
  zh: {
    checkStopped: 'Lean 在此命令或之前的某个命令处停止了对证明的检查，但没有说明原因，因此证明未被接受。',
    copied: '已复制',
    preparing: '正在准备 Lean 库…',
  },
}

/** The texts of the first of `wanted` (language tags) that has them, else English */
export function textsFor(...wanted) {
  for (const w of wanted) {
    if (!w) continue
    if (STRINGS[w]) return STRINGS[w]
    const base = w.split('-')[0]
    if (base === 'pt') return STRINGS['pt-BR']
    if (STRINGS[base]) return STRINGS[base]
  }
  return STRINGS.en
}

/**
 * The texts of the page, in the language of its interface: the game client and the console
 * declare it as the document's language (the client: web/patch-client.py)
 */
export function pageTexts() {
  return textsFor(document.documentElement.lang)
}
