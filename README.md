# cbshot

An interactive X11 screenshot tool written in [C!](https://github.com/Yeyito777/cbang).
Run `cbshot` to copy a PNG, or
`cbshot --stdout > shot.png` for a file. Cancelling exits with status 2,
writes no image and leaves the clipboard alone.

- Click a window, including its border, or drag over a region in either direction.
  A click on the bare desktop selects the monitor under the pointer, or the
  whole desktop where RandR knows no monitor there.
- A drag that ends less than 6 pixels from its starting point counts as a
  click on the original window. The outline shows what releasing would select.
- Return and keypad Enter act like the left button. Hold either to drag.
- During a drag, hold Space to move the region, or nudge the starting corner
  with arrow keys.
- Escape, right-click or any other key cancels, including Shift and Super.

Screenshots omit the pointer. If copying fails, cbshot displays an error
through `notify-send` when available. In `--stdout` mode, errors go to stderr.

## Install

On a local 24-bit X11 display with SHAPE, XKEYBOARD and 32-bit BGRX pixels, install
[cbang](https://github.com/Yeyito777/cbang), Python 3 with Pillow, xclip
and, to run the installer, GNU coreutils 9.5 or newer.

```sh
git clone https://github.com/Yeyito777/cbshot.git
cd cbshot
make install
```

Bind `~/.local/bin/cbshot` to a shortcut in your window manager. For example,
use Super+S in [cbwm](https://github.com/Yeyito777/cbwm).

`make install` builds a complete copy, with its own `cbang`, in
`~/.local/lib/cbshot` and links `~/.local/bin/cbshot` to it. Editing, breaking
or moving this checkout does not touch the shortcut. Set `PREFIX` to install
elsewhere. Run `make install` again to update. The installer compiles the new
copy before replacing the old one in one step. If compilation fails, the
previous copy stays in place.
A selector that is open changes to the new code. The installer refuses to
replace anything at these paths that it did not make, except a link in `bin`.

To try a change first, run `./cbshot` here. With that selector open,
`cbang apply .` updates it.

## Design

The C! program in `changeable/` speaks X11 directly over its local socket.
It uses the display's Xauthority entry for login, gets the keyboard mapping
from X and grabs the keyboard and pointer before showing the crosshair.
On XInput 2 desktops, cbshot also grabs the enabled mice attached to that
pointer. This keeps apps such as SDL terminals from receiving a second copy
of the selection click through per-device events. The outline
is a shaped window with an empty input region. Its class keeps the existing
picom exclusions for slop. No maim or slop process runs.

When a selection ends or is cancelled, the outline goes at once, but the
grabs stay until every key and button is up. A held Escape or Space therefore
never repeats into the window below. A release that never comes is given up on
after five seconds without a new press. For a completed selection, the
program takes one GetImage of the visible desktop crop, which includes
overlapping windows as seen on screen.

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
dwm -e cbshot-test exec -- python3 test_install.py
dwm stop cbshot-test
```

`test_install.py` installs into a temporary `PREFIX`. To also exercise a nested
cbwm whose Super+S calls cbshot, use
`dwm -e cbshot-test exec -- env TEST_HOTKEY=1 python3 test.py`.
The tests use synthetic input, replace the nested clipboard, define and remove
virtual monitors with xrandr and use a stub `notify-send`.
