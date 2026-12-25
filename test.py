"""Run only under dwm -e NAME exec, in an otherwise idle Xephyr."""
from io import BytesIO
from pathlib import Path
import os
import subprocess
import time
from PIL import Image
from Xlib import X, XK, display
from Xlib.ext import xtest

if not os.environ.get('DWM_INSTANCE') or os.environ['DISPLAY'].split('.')[0] == ':0':
    raise SystemExit("test requires a nested dwm instance")
d = display.Display()
root = d.screen().root
size = root.get_geometry()
cmd = str(Path(__file__).resolve().parent / 'cbshot')
clip = ['xclip', '-selection', 'clipboard']
win = root.create_window(130, 100, 480, 350, 2, X.CopyFromParent,
                         background_pixel=0x1967b1, border_pixel=0xed8741, override_redirect=1)
win.map()
win.set_input_focus(X.RevertToPointerRoot, X.CurrentTime)
win.change_attributes(event_mask=X.KeyPressMask | X.KeyReleaseMask)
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
    return any(w.get_wm_class() == ('cbshot', 'slop') and w.get_attributes().map_state == X.IsViewable
               for w in root.query_tree().children)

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

blue = (25, 103, 177)
p = start()
drag((210, 155), (381, 300))
check(result(p), (172, 146), blue)
p = start()
drag((381, 300), (210, 155))
check(result(p), (172, 146), blue)
for via in ('mouse', 'Return', 'KP_Enter'):
    p = start()
    drag((220, 180), (220, 180), via)
    im = check(result(p), (484, 354), blue)
    assert im.getpixel((0, 0)) == (237, 135, 65)
    assert len(im.crop((68,60,112,103)).getcolors()) > 1, 'missing cursor'
p = start()
drag((213, 183), (350, 312), 'Return')
check(result(p), (138, 130), blue)
d.sync()
while d.pending_events():
    assert d.next_event().type not in (X.KeyPress, X.KeyRelease), 'key leaked'
p = start()
motion(200, 180)
button(True)
motion(330, 285)
key('space', True)
motion(360, 315)
key('space', False)
key('Left', True)
key('Left', False)
button(False)
check(result(p), (132, 106), blue)
p = start()
drag((size.width - 1, size.height - 1), (0, 0))
check(result(p), (size.width, size.height), None)
# Clipboard and cancellation: deliberately seed text before either cancel path.
subprocess.run(clip, input=b'previous clipboard', check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
for cancel in ('Escape', 'right'):
    p = start(True)
    if cancel == 'right':
        button(True, 3)
        button(False, 3)
    else:
        key('Escape', True)
        key('Escape', False)
    assert result(p, 2) == b''
    assert subprocess.check_output(clip + ['-o']) == b'previous clipboard'
print('both cancellations preserved clipboard')
p = start(True)
drag((200, 180), (409, 297))
result(p)
def read_png():
    return subprocess.check_output(clip + ['-o', '-t', 'image/png'], timeout=4)
check(read_png(), (210, 118), blue)
if os.getenv('TEST_HOTKEY'):
    start(hotkey=True)
    drag((201, 176), (456, 390))
    wait_for(lambda: not ready())
    wait_for(lambda: Image.open(BytesIO(read_png())).size == (256, 215))
    check(read_png(), (256, 215), blue)
    print('Super+S passed')
