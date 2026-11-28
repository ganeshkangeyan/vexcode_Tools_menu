"""
Recorders installed into the page before VEXcode loads (like the Save/Open
mocks), so tests can check things a browser test can't see or hear directly.

Speech
------
A test can't hear audio, so instead it checks what VEXcode *asks the
browser to say*: every speechSynthesis.speak() call is recorded with its
text, language, pitch, rate and voice before being passed on to the real
engine. The real engine still runs -- so the app's own speaking state
(Test Voice turning into a red Stop button, onend events...) behaves
exactly as for a user -- but at volume 0, so test runs don't talk out loud.
The recorded volume is the app's own value, before it's muted.
speechSynthesis.cancel() calls are counted (that's what Stop does).

Keyboard shortcuts
------------------
For every Ctrl/Cmd key press, records whether the page called
preventDefault() -- i.e. VEXcode handled the shortcut itself and blocked
the browser's own action for it (Ctrl+H = History, Ctrl+S = Save page,
Ctrl+O = Open file). Playwright's key presses go to the page, not to
Chrome's own menus, so "Chrome didn't open History" can't be observed
directly; "VEXcode blocked the default" is the part a page test can check.
"""
from playwright.sync_api import Page

_SCRIPT = r"""
(() => {
  window.__vexSpoken = [];
  window.__vexSpeechCancels = 0;
  if (window.speechSynthesis) {
    const realSpeak = speechSynthesis.speak.bind(speechSynthesis);
    const realCancel = speechSynthesis.cancel.bind(speechSynthesis);
    speechSynthesis.speak = (u) => {
      window.__vexSpoken.push({text: u.text, lang: u.lang, pitch: u.pitch, rate: u.rate,
                               volume: u.volume, voice: u.voice ? u.voice.name : null});
      u.volume = 0;
      return realSpeak(u);
    };
    speechSynthesis.cancel = () => { window.__vexSpeechCancels++; return realCancel(); };
  }
  window.__vexKeys = [];
  window.addEventListener('keydown', (e) => {
    if (!(e.ctrlKey || e.metaKey) || ['Control', 'Meta', 'Shift', 'Alt'].includes(e.key)) return;
    // read defaultPrevented after every handler for this event has run
    setTimeout(() => window.__vexKeys.push({key: e.key.toLowerCase(), prevented: e.defaultPrevented}), 0);
  }, true);
})();
"""


def install(page: Page):
    page.add_init_script(_SCRIPT)


def spoken(page: Page) -> list:
    return page.evaluate("() => window.__vexSpoken")


def clear_spoken(page: Page):
    page.evaluate("() => { window.__vexSpoken = []; window.__vexSpeechCancels = 0; }")


def speech_cancels(page: Page) -> int:
    return page.evaluate("() => window.__vexSpeechCancels")


def key_presses(page: Page) -> list:
    return page.evaluate("() => window.__vexKeys")


def clear_key_presses(page: Page):
    page.evaluate("() => { window.__vexKeys = []; }")
