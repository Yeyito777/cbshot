"""make install into a temporary PREFIX, under dwm -e NAME exec like test.py."""
import shutil
import testlib
from testlib import *

work = Path(scratch.name)
source, prefix = work / 'checkout', work / 'a prefix'
source.mkdir()
for name in ('cbshot', 'install.sh', 'Makefile'):
    shutil.copy(here / name, source)
shutil.copytree(here / 'changeable', source / 'changeable')
home, link = prefix / 'lib/cbshot', prefix / 'bin/cbshot'
main = source / 'changeable/main.cbang'
good = main.read_text()

def install(expect=0):
    r = subprocess.run(['make', '-C', source, 'install', f'PREFIX={prefix}'], capture_output=True, text=True, timeout=60)
    assert (r.returncode == 0) == (expect == 0), r.stdout + r.stderr
    left = [f.name for f in (prefix / 'lib').iterdir() if f.name != 'cbshot']
    assert not left, left
    return r.stdout + r.stderr

def shoot():
    p = start()
    drag((210, 155), (381, 300))
    check(result(p), (172, 146), blue)

def builds():
    return sorted(f.name for f in (home / 'binary').glob('*.so'))

# What this did not make stays: a directory, a link to one, a program.
def refused(path):
    assert 'move it away first' in install(expect=1)
    assert path.exists()
(prefix / 'lib').mkdir(parents=True)
home.mkdir()
(home / 'precious').write_text('mine')
refused(home / 'precious')
home.rename(work / 'other')
home.symlink_to(work / 'other')
refused(work / 'other/precious')
assert home.is_symlink()
home.unlink()
link.write_text('mine')
refused(link)
assert link.read_text() == 'mine' and not link.is_symlink()
link.unlink()
print('unrelated files are not replaced')

link.symlink_to(work / 'other')     # an older install may have linked elsewhere
install()
testlib.cmd = str(link)
assert link.resolve() == home / 'cbshot' and not home.is_symlink()
first = builds()
assert len(first) == 1
shoot()
assert builds() == first, 'the first start had to compile'
print('installed and already compiled')

# Broken or missing sources and a missing compiler do not reach the shortcut.
main.write_text(good + 'garbage(\n')
assert 'error' in install(expect=1)
shoot()
source.rename(work / 'gone')
path = os.environ['PATH']
os.environ['PATH'] = scratch.name + ':/usr/bin:/bin'
assert not shutil.which('cbang')
shoot()
os.environ['PATH'] = path
(work / 'gone').rename(source)
print('independent of its checkout and of cbang')

# Installing with a selector open changes that selector, also when its memory changes.
main.write_text(good.replace('void init() { }', 'int added = 7; void init() { }'))
p = start()
out = install()
assert 'keeps its old code' not in out and ('after' in out or 'ok' in out), out
status = subprocess.check_output([home / 'cbang', 'dump', home, 'added'], text=True)
assert '7' in status, status
assert p.poll() is None and ready()
drag((210, 155), (381, 300))
check(result(p), (172, 146), blue)
shoot()
print('live apply reached the open selector:', status.strip())

# A source that stopped compiling after all: say it.
installed = home / 'changeable/main.cbang'
installed.write_text(good + 'garbage(\n')
r = subprocess.run([link], capture_output=True, text=True, timeout=10)
note = notified()
assert r.returncode == 1 and note.startswith('1|cbshot: ') and 'error' in note, note
print('notified:', note.strip())
main.write_text(good)
install()
shoot()
