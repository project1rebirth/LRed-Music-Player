#!/usr/bin/env python3
"""Мутация linux_shell.py: webkit2gtk 2.46+ выпилил deprecated get_*-аксессоры
из GIR (симптом CI: 'WebView' object has no attribute 'get_is_loading'),
свойства же доступны на всех версиях. Заменяем на хелпер _wp() с фолбэком
метод -> свойство + фикс ариty connect("mouse-target-changed").
"""
from pathlib import Path

P = Path("/home/z/my-project/lred-browser/lred_browser/linux_shell.py")
s = P.read_text(encoding="utf-8")

HELPER = '''def _wp(wv, name):
    """Свойство WebKit-объекта независимо от версии GIR: в webkit2gtk 2.46+
    deprecated get_*-аксессоры выпилены из интроспекции ('WebView' object has
    no attribute 'get_is_loading'), свойства же (wv.props.*) работают и на
    новых, и на старых версиях. Порядок: метод -> свойство."""
    m = getattr(wv, "get_" + name, None)
    if m is not None:
        try:
            return m()
        except Exception:
            pass
    return getattr(wv.props, name)


class LinuxBrowser:'''
assert "\n\nclass LinuxBrowser:" in s, "anchor class"
s = s.replace("\n\nclass LinuxBrowser:", "\n\n" + HELPER, 1)

# ариty: лишний user-data-аргумент — handler ловил 5 позиционных вместо 4;
# sender сигнал'а и есть нужный WebView
old_conn = 'wv.connect("mouse-target-changed", self._on_mouse_target, wv)'
new_conn = 'wv.connect("mouse-target-changed", self._on_mouse_target)'
assert old_conn in s
s = s.replace(old_conn, new_conn)

for old, new in [
    ("wv.get_settings()", '_wp(wv, "settings")'),
    ("wv.get_title()", '_wp(wv, "title")'),
    ("wv.get_uri()", '_wp(wv, "uri")'),
    ("wv.get_is_loading()", '_wp(wv, "is_loading")'),
]:
    s = s.replace(old, new)

P.write_text(s, encoding="utf-8")
print("mutated: _wp helper + connect fix +",
      s.count('_wp(wv'), "call sites")
