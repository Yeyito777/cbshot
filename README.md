# cbshot

An interactive X11 screenshot tool written in [C!](https://github.com/Yeyito777/cbang).
Run `cbshot` to copy a PNG, or
`cbshot --stdout > shot.png` for a file. Cancelling exits with status 2,
writes no image and leaves the clipboard alone.

- Click a window, including its border, or drag over a region in either direction.
  A click on the desktop selects the whole desktop.
- Return and keypad Enter act like the left button. Hold either to drag.
- During a drag, hold Space to move the region, or nudge the starting corner
  with arrow keys. Escape or right-click cancels.

## Install

On a local 24-bit X11 display with SHAPE and 32-bit BGRX pixels, install
[cbang](https://github.com/Yeyito777/cbang), Python 3 with Pillow and xclip.

```sh
git clone https://github.com/Yeyito777/cbshot.git
cd cbshot
make install
```

Bind `~/.local/bin/cbshot` to a shortcut in your window manager. For example,
use Super+S in [cbwm](https://github.com/Yeyito777/cbwm). The installed command
is a symlink, so keep this checkout in place.
After editing, `cbang build .` precompiles the next start. With a selector
open, `cbang apply .` can update the running C! code.

## Design

The C! program in `changeable/` speaks X11 directly over its local socket.
It uses the display's Xauthority entry for login, gets the keyboard mapping
from X and grabs both input devices before showing the crosshair. The outline
is a shaped window with an empty input region. Its class keeps the existing
picom exclusions for slop. No maim or slop process runs.

The program removes the outline and releases input before taking one
GetImage of the visible desktop crop. It blends the normal pointer if XFixes
is available. The result includes overlapping windows as seen on screen.
This targets the interactive shortcut, not maim's other command-line modes.

Headless C! has no system clipboard. The Python launcher receives the size
and BGRX pixels through a private local socket, encodes a PNG with Pillow
and calls xclip only after a complete capture. No image is saved to disk.
The launcher uses the same cbang project for every invocation, so only one
selection runs at a time.

## Tests

With Python Xlib and the dwm CLI, run in a disposable, idle nested display:

```sh
dwm start cbshot-test
dwm -e cbshot-test exec -- python3 test.py
dwm stop cbshot-test
```

To also exercise a nested cbwm whose Super+S calls cbshot, use
`dwm -e cbshot-test exec -- env TEST_HOTKEY=1 python3 test.py`.
The tests use synthetic input and replace the nested clipboard.
