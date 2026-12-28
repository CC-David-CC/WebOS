"""Package the Cardboard gateway and an independent, pinned print adapter.

Read source blobs directly from Git. The VectorCraft viewer stays on its own
pin. The older Rust print libraries never replace files in its working tree.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile

from component_sources import read_pins

ROOT = Path(__file__).resolve().parent.parent
APP = 'apps/cardboard-studio'
VECTOR = 'apps/vectorcraft'
CORE = ('__init__', 'model', 'pieces', 'labels', 'placement_guide', 'plans',
        'examples', 'studies', 'thumbnail', 'fabrication', 'bundle')


def git(repo, *args):
    return subprocess.check_output(['git', '--no-optional-locks', '-C', repo, *args])


def materialize(repo, pin, dest, *paths):
    with tempfile.TemporaryFile() as archive:
        subprocess.run(['git', '-C', repo, 'archive', '--format=tar', pin, '--', *paths],
                       stdout=archive, check=True)
        archive.seek(0)
        with tarfile.open(fileobj=archive) as tree:
            tree.extractall(path=dest, filter='data')


def build(app, pin, vector, library, out):
    env = os.environ.copy()
    target = Path(env.get('CARGO_TARGET_DIR') or app / 'laser/target').resolve()
    target.mkdir(parents=True, exist_ok=True)
    env['CARGO_TARGET_DIR'] = str(target)
    with tempfile.TemporaryDirectory(prefix='cardboard-', dir=target) as temp:
        work = Path(temp)
        materialize(app, pin, work / 'cardboard-studio', 'laser')
        materialize(vector, library, work / 'vectorcraft')
        flags = env.get('CARGO_ENCODED_RUSTFLAGS')
        options = flags.split('\x1f') if flags else env.get('RUSTFLAGS', '').split()
        cargo = Path(env.get('CARGO_HOME') or Path.home() / '.cargo').resolve()
        for path, replacement in ((cargo, '/cargo'), (target, '/target'), (work, '/src')):
            options.append(f'--remap-path-prefix={path}={replacement}')
        env['CARGO_ENCODED_RUSTFLAGS'] = '\x1f'.join(options)
        result = subprocess.run(['cargo', 'build', '--release', '--locked', '--message-format=json-render-diagnostics'],
                                cwd=work / 'cardboard-studio/laser', stdout=subprocess.PIPE,
                                check=True, text=True, env=env)
        artifacts = [json.loads(line) for line in result.stdout.splitlines()]
        binary, = (item['executable'] for item in artifacts if item.get('executable')
                   and item['target']['name'] == 'cardboard-ai')
        shutil.copyfile(binary, out)


def package(out, pin, app=ROOT / APP, vector=ROOT / VECTOR, encoder=None, expected=None):
    if out.exists() or out.is_symlink():
        raise ValueError('Choose a new package directory')
    if not re.fullmatch('[a-f0-9]{40}', pin):
        raise ValueError('Expected an exact Cardboard Git revision')
    library = git(app, 'show', pin + ':laser/vectorcraft.rev').decode().strip()
    if not re.fullmatch('[a-f0-9]{40}', library):
        raise ValueError('Invalid print library revision')
    if (encoder is None) != (expected is None):
        raise ValueError('An external build requires its SHA-256')
    if encoder and (not encoder.is_file() or encoder.is_symlink() or
                    sha256(encoder.read_bytes()).hexdigest() != expected):
        raise ValueError('Print adapter digest mismatch')
    out.mkdir(parents=True)
    (out / 'app').mkdir()
    for name in CORE:
        source = 'app/' + name + '.py'
        (out / source).write_bytes(git(app, 'show', pin + ':' + source))
    for name in git(app, 'ls-tree', '-r', '--name-only', pin, '--',
                    'server/__init__.py', 'server/migrations').decode().splitlines():
        target = out / Path(name).relative_to('server')
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(git(app, 'show', pin + ':' + name))
    materialize(vector, library, out / 'vectorcraft', 'LICENSE-APACHE', 'LICENSE-MIT', 'NOTICE', 'licenses')
    binary = out / 'cardboard-ai'
    if encoder:
        shutil.copyfile(encoder, binary)
        if sha256(binary.read_bytes()).hexdigest() != expected:
            raise ValueError('Changed print adapter')
    else:
        build(app, pin, vector, library, binary)
    binary.chmod(0o750)
    receipt = dict(cardboard=pin, vectorcraftPrint=library, encoderSHA256=sha256(binary.read_bytes()).hexdigest())
    (out / 'print-source.json').write_text(json.dumps(receipt, indent=2) + '\n')
    return receipt


if __name__ == '__main__':
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('--app', type=Path, default=ROOT / APP)
    parser.add_argument('--vector', type=Path, default=ROOT / VECTOR)
    parser.add_argument('--encoder', type=Path)
    parser.add_argument('--expected', help='SHA-256 of an already qualified, target-compatible print adapter')
    args = parser.parse_args()
    print(json.dumps(package(args.out, read_pins(ROOT)[APP]['commit'], args.app, args.vector,
                             args.encoder, args.expected)))
