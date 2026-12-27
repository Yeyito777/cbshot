"""Run only under dwm -e NAME exec, in an otherwise idle Xephyr."""
from testlib import *
from Xlib.ext import xinput as xi

# SDL terminals subscribe to individual devices as well as the master
# pointer. A core grab alone leaves the device's copy of each click live.
d.xinput_query_version()
win.xinput_select_events([(xi.AllDevices, xi.ButtonPressMask | xi.ButtonReleaseMask)])
d.sync()

def device_buttons():
    d.sync()
    seen = []
    while d.pending_events():
        ev = d.next_event()
        if ev.type == 35 and ev.extension == d.display.get_extension_major(xi.extname):
            seen.append(ev.evtype)
    return seen

for via in ('click', 'drag', 'cancel'):
    p = start()
    if via == 'cancel':
        button(True, 3)
        button(False, 3)
        result(p, 2)
    else:
        drag((210, 155), (381, 300) if via == 'drag' else (210, 155))
        check(result(p), (172, 146) if via == 'drag' else (484, 354), blue)
    leaked = device_buttons()
    assert not leaked, (via, 'XInput buttons leaked', leaked)
    assert d.get_input_focus().focus == win
    button(True)
    button(False)
    seen = device_buttons()
    assert xi.ButtonPress in seen and xi.ButtonRelease in seen, (via, 'still grabbed', seen)
win.xinput_select_events([(xi.AllDevices, 0)])
d.sync()
print('XInput clicks stayed in the selector and resumed afterwards')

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
    assert len(im.crop((2, 2, 482, 352)).getcolors()) == 1, 'something is drawn over the window'
p = start()
drag((213, 183), (350, 312), 'Return')
check(result(p), (138, 130), blue)
quiet('clicks and drags')

# A slip, a drag that comes back and a slip off the window's edge are clicks.
p = start()
drag((220, 180), (224, 183))
check(result(p), (484, 354), blue)
p = start()
motion(220, 180)
button(True)
motion(300, 260)
motion(223, 180)
button(False)
check(result(p), (484, 354), blue)
p = start()
drag((612, 200), (616, 200))
check(result(p), (484, 354), blue)
p = start()
drag((220, 180), (226, 180))
check(result(p), (7, 1))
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

def check_hold(p, seconds):
    # Span the autorepeat delay and fail as soon as the grab ends early.
    until = time.monotonic() + seconds
    def still_running():
        assert p.poll() is None, 'selector quit before release'
        return time.monotonic() >= until
    wait_for(still_running)

# Holding Return is one drag, however often it repeats.
p = start()
motion(220, 180)
key('Return', True)
d.sync()
check_hold(p, 1)
motion(300, 260)
key('Return', False)
check(result(p), (81, 81), blue)

# The grabs last until what is held comes up.
def held(what, press, let_go, expect):
    p = start()
    press()
    d.sync()
    try:
        wait_for(lambda: not ready())
        check_hold(p, 1.2)
    finally:
        let_go()
        d.sync()
    data = result(p, expect)
    quiet(what)
    return data
held('held Escape', lambda: key('Escape', True), lambda: key('Escape', False), 2)
held('held right button', lambda: button(True, 3), lambda: button(False, 3), 2)
held('another held key', lambda: key('x', True), lambda: key('x', False), 2)
def with_space():
    motion(220, 180)
    button(True)
    motion(300, 260)
    key('space', True)
    button(False)
check(held('Space held past the drag', with_space, lambda: key('space', False), 0), (81, 81), blue)
def escape_in_drag():
    button(True)
    motion(300, 260)
    key('Escape', True)
    key('Escape', False)
held('button held past Escape', escape_in_drag, lambda: button(False), 2)
p = start()             # a release that never comes: Shift does not repeat
key('Shift_L', True)
d.sync()
t = time.monotonic()
assert p.wait(8) == 2 and 4 < time.monotonic() - t < 7
key('Shift_L', False)
d.sync()
print('a lost release lets go after', round(time.monotonic() - t, 1), 's')

# The bare desktop: the monitor under the pointer, else everything.
def desktop(at, dimensions):
    p = start()
    drag(at, at)
    check(result(p), dimensions)
output = subprocess.check_output(['xrandr'], text=True, stderr=subprocess.DEVNULL).split(' connected')[0].split()[-1]
def monitors(*geometries):
    for i in range(2):
        subprocess.run(['xrandr', '--delmonitor', f'cbshot{i}'], stderr=subprocess.DEVNULL)
    for i, (g, out) in enumerate(zip(geometries, (output, 'none'))):
        subprocess.run(['xrandr', '--setmonitor', f'cbshot{i}', g, out], check=True, stderr=subprocess.DEVNULL)
    listed = subprocess.check_output(['xrandr', '--listmonitors'], text=True, stderr=subprocess.DEVNULL)
    assert listed.startswith(f'Monitors: {len(geometries) or 1}\n'), listed
desktop((900, 600), (size.width, size.height))
try:
    monitors('700/200x640/200+0+0', '500/200x640/200+700+0')
    desktop((60, 600), (700, 640))
    desktop((900, 600), (500, 640))
    desktop((699, 600), (700, 640))
    desktop((700, 600), (500, 640))
    desktop((900, 700), (size.width, size.height))  # on neither
finally:
    monitors()

# Clipboard and cancellation: deliberately seed text before either cancel path.
subprocess.run(clip, input=b'previous clipboard', check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
for cancel in ('Escape', 'right', 'Shift_L'):
    p = start(True)
    if cancel == 'right':
        button(True, 3)
        button(False, 3)
    else:
        key(cancel, True)
        key(cancel, False)
    assert result(p, 2) == b''
    assert subprocess.check_output(clip + ['-o']) == b'previous clipboard'
assert notified() == ''
print('every cancellation preserved the clipboard')

# Failures leave the clipboard alone and say so in one notification.
def failing(words, **env):
    r = subprocess.run([cmd], env=os.environ | env, capture_output=True, text=True, timeout=10)
    note = notified()
    assert r.returncode == 1 and words in r.stderr, (r.returncode, r.stderr)
    assert note.startswith('1|cbshot: ') and words in note and note.count('\n') == 1, note
    assert subprocess.check_output(clip + ['-o']) == b'previous clipboard'
    print('notified:', note.strip())
win.grab_pointer(False, X.ButtonPressMask, X.GrabModeAsync, X.GrabModeAsync, 0, 0, X.CurrentTime)
d.sync()
failing('another program is using the pointer')
d.ungrab_pointer(X.CurrentTime)
win.grab_keyboard(False, X.GrabModeAsync, X.GrabModeAsync, X.CurrentTime)
d.sync()
failing('another program is using the keyboard')
d.ungrab_keyboard(X.CurrentTime)
d.sync()
failing('NotFound', DISPLAY=':987')
r = subprocess.run([cmd, '--stdout'], env=os.environ | {'DISPLAY': ':987'}, capture_output=True)
assert r.returncode == 1 and not r.stdout and notified() == '', 'stdout mode only uses stderr'

# Ending the launcher ends the selector and its grabs.
p = start()
p.terminate()
assert p.wait(4) == 143
wait_for(lambda: not ready())
assert win.grab_keyboard(False, X.GrabModeAsync, X.GrabModeAsync, X.CurrentTime) == X.GrabSuccess
d.ungrab_keyboard(X.CurrentTime)
d.sync()
print('SIGTERM leaves no selector')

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
