"""Local Lighthouse dependency probe, without navigation or downloads."""
import os
from pathlib import Path
import subprocess

from ..scope import ScopeError


_PROBE = r"""
import {createRequire} from 'node:module';
import {join, relative, isAbsolute} from 'node:path';
import {realpathSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
const [major, minor] = process.versions.node.split('.').map(Number);
if (major < 22 || (major === 22 && minor < 19)) process.exit(21);
try {
  const root = realpathSync(join(process.cwd(), 'node_modules'));
  const local = p => {
    const resolved = realpathSync(p);
    const rel = relative(root, resolved);
    if (!rel || rel === '..' || rel.startsWith('..' + (process.platform === 'win32' ? '\\' : '/')) || isAbsolute(rel)) throw Error();
    return resolved;
  };
  const require = createRequire(join(process.cwd(), 'package.json'));
  const entry = local(require.resolve('lighthouse'));
  const puppeteer = local(createRequire(entry).resolve('puppeteer-core'));
  const lighthouse = await import(pathToFileURL(entry).href);
  const browser = await import(pathToFileURL(puppeteer).href);
  if (typeof lighthouse.default !== 'function' || typeof browser.default?.connect !== 'function') throw Error();
  process.stdout.write('AXWI_RUNTIME_READY');
} catch { process.exitCode = 22; }
"""


def probe_runtime(node, root):
    """Check the actual local Node and module imports; never contact a site."""
    environment = {k: v for k, v in os.environ.items() if k.upper() not in
                   {'NODE_OPTIONS', 'NODE_PATH', 'NODE_USE_ENV_PROXY'}}
    try:
        executable = Path(node).resolve(strict=True)
        directory = Path(root).resolve(strict=True)
        if not executable.is_file() or not directory.is_dir():
            raise OSError
        result = subprocess.run([str(executable), '--input-type=module', '--eval', _PROBE],
                                cwd=directory, env=environment, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                timeout=15, check=False)
    except subprocess.TimeoutExpired:
        raise ScopeError('LIGHTHOUSE_PREFLIGHT_TIMEOUT') from None
    except (OSError, ValueError):
        raise ScopeError('LIGHTHOUSE_RUNTIME_MISSING') from None
    if result.returncode == 21:
        raise ScopeError('LIGHTHOUSE_NODE_UNSUPPORTED')
    if result.returncode != 0 or result.stdout != b'AXWI_RUNTIME_READY':
        raise ScopeError('LIGHTHOUSE_DEPENDENCIES_UNAVAILABLE')
