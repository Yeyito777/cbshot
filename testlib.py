"""A window, synthetic input and a stub notify-send for the tests, in an otherwise idle Xephyr."""
from io import BytesIO
from pathlib import Path
import os
import subprocess
import tempfile
import time
from PIL import Image
from Xlib import X, XK, display
from Xlib.error import BadWindow
from Xlib.ext import xtest

if not os.environ.get('DWM_INSTANCE') or os.environ['DISPLAY'].split('.')[0] == ':0':
    raise SystemExit("test requires a nested dwm instance")
d = display.Display()
root = d.screen().root
size = root.get_geometry()
here = Path(__file__).resolve().parent
cmd = str(here / 'cbshot')
blue = (25, 103, 177)

# Never the real notify-send: its daemon may belong to another display.
scratch = tempfile.TemporaryDirectory(prefix='cbshot-test-')
notes = Path(scratch.name) / 'notes'
stub = Path(scratch.name) / 'notify-send'
stub.write_text(f'#!/bin/sh\nprintf "%s|%s\\n" "$#" "$1" >> "{notes}"\n')
stub.chmod(0o755)
os.environ['PATH'] = scratch.name + ':' + os.environ['PATH']
clip = ['xclip', '-selection', 'clipboard']
win = root.create_window(130, 100, 480, 350, 2, X.CopyFromParent,
                         background_pixel=0x1967b1, border_pixel=0xed8741, override_redirect=1)
win.map()
win.set_input_focus(X.RevertToPointerRoot, X.CurrentTime)
win.change_attributes(event_mask=X.KeyPressMask | X.KeyReleaseMask |
                      X.ButtonPressMask | X.ButtonReleaseMask)
d.sync()

def wait_for(predicate, timeout=4):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if predicate():
            return
        time.sleep(.005)
    raise AssertionError("timeout: " + str(predicate))

def motion(x, y):
    xtest.fake_input(d, X.MotionNotify, x=x, y=y)

def button(down, b=1):
    xtest.fake_input(d, X.ButtonPress if down else X.ButtonRelease, b)

def key(name, down):
    xtest.fake_input(d, X.KeyPress if down else X.KeyRelease, d.keysym_to_keycode(XK.string_to_keysym(name)))

def pixel(x, y):
    return int.from_bytes(root.get_image(x, y, 1, 1, X.ZPixmap, 0xffffff).data, 'little') & 0xffffff

def ready():
    def outline(w):
        try:
            return w.get_wm_class() == ('cbshot', 'slop') and w.get_attributes().map_state == X.IsViewable
        except BadWindow:           # closed since the list was made
            return False
    return any(outline(w) for w in root.query_tree().children)

def start(clipboard=False, hotkey=False):
    motion(200, 180)
    d.sync()
    if hotkey:
        key('Super_L', True)
        key('s', True)
        key('s', False)
        key('Super_L', False)
        d.sync()
        wait_for(ready)
        return
    p = subprocess.Popen([cmd] + ([] if clipboard else ['--stdout']), stdout=subprocess.PIPE)
    wait_for(lambda: ready() or p.poll() is not None)
    assert p.poll() is None, p.returncode
    wait_for(lambda: pixel(129, 100) == 0x808080)
    return p

def result(p, expect=0):
    d.sync()
    data = p.communicate(timeout=6)[0]
    assert p.returncode == expect, (p.returncode, expect)
    assert not ready()
    return data

def check(data, dimensions, color=None):
    im = Image.open(BytesIO(data))
    assert im.format == 'PNG'
    im.load()
    assert im.size == dimensions, (im.size, dimensions)
    if color:
        assert im.getpixel((12, 12)) == color, im.getpixel((12, 12))
    print('PNG', im.size, len(data), 'bytes')
    return im

def drag(a, b, via='mouse'):
    motion(*a)
    if via == 'mouse': button(True)
    else: key(via, True)
    motion(*b)
    if via == 'mouse': button(False)
    else: key(via, False)
    d.sync()

def quiet(what):
    """No key or button got through to the window below."""
    d.sync()
    seen = []
    while d.pending_events():
        seen.append(d.next_event().type)
    leaked = [t for t in seen if t in (X.KeyPress, X.KeyRelease, X.ButtonPress, X.ButtonRelease)]
    assert not leaked, (what, 'leaked', leaked)
    print('nothing leaked:', what)

def notified():
    text = notes.read_text() if notes.exists() else ''
    notes.unlink(missing_ok=True)
    return text
