"""Build isolated dev artifacts; no downloads, permissions, or sale approval."""
import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import zipfile

if __package__:
    from .bundle_manifest import check_source, file_digest, verify_manifest, write_manifest
    from .license_inventory import write_inventory
    from .native_inventory import write_native_inventory
    from .runtime_lock import read_lock, verify_external_inputs
    from .npm_notice_stage import select_notice_source, stage_npm_notices
    from .chromium_notice_stage import stage_chromium_notice
    from .node_notice_stage import stage_node_notice
    from .axe_source_stage import prepare_axe_source, stage_axe_source
    from .customer_guide_stage import stage_customer_guide
else:
    from bundle_manifest import check_source, file_digest, verify_manifest, write_manifest
    from license_inventory import write_inventory
    from native_inventory import write_native_inventory
    from runtime_lock import read_lock, verify_external_inputs
    from npm_notice_stage import select_notice_source, stage_npm_notices
    from chromium_notice_stage import stage_chromium_notice
    from node_notice_stage import stage_node_notice
    from axe_source_stage import prepare_axe_source, stage_axe_source
    from customer_guide_stage import stage_customer_guide

ROOT = Path(__file__).resolve().parents[1]
PROFILES = ('DEVELOPMENT', 'STANDARD', 'DELUXE', 'PREMIUM')
WEB_ASSET = Path('ax_web_inspector/gui_web/index.html')


def web_asset(source_root):
    asset = Path(source_root) / WEB_ASSET
    info = file_digest(asset)
    if not 0 < info['bytes'] <= 512 * 1024:
        raise ValueError('WEB_UI_ASSET_INVALID')
    return asset, info


def verify_web_asset(bundle, expected):
    candidates = [Path(bundle) / base / WEB_ASSET for base in ('_internal', '.')]
    present = [p for p in candidates if p.exists() or p.is_symlink()]
    if len(present) != 1 or file_digest(present[0]) != expected:
        raise ValueError('WEB_UI_ASSET_MISMATCH')
    return expected


def profile_source(profile):
    if profile not in PROFILES:
        raise ValueError('BUILD_PROFILE_INVALID')
    return f"PROFILE = {profile!r}\n"


def runtime_inventory():
    versions = {}
    for name in ('playwright', 'pyinstaller'):
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None
    return {'python': platform.python_version(), 'platform': platform.system(),
            'dependencies': versions, 'release_approved': False}


def _new_destination(parent, name):
    path = Path(parent).resolve(strict=True)
    if not path.is_dir():
        raise ValueError('OUTPUT_PARENT_INVALID')
    dest = path / name
    # Exclusive directory prevents overwrite of existing artifacts.
    dest.mkdir(exist_ok=False)
    return dest


def source_archive(parent, profile='DEVELOPMENT'):
    profile_text = profile_source(profile)
    html, html_info = web_asset(ROOT / 'src')
    with html.open('rb') as stream:
        html_bytes = stream.read(512 * 1024 + 1)
    if len(html_bytes) != html_info['bytes'] or hashlib.sha256(html_bytes).hexdigest() != html_info['sha256']:
        raise ValueError('WEB_UI_ASSET_MISMATCH')
    dest = _new_destination(parent, 'axwi-dev-source')
    path = dest / 'ax-web-inspector-dev.pyz'
    sources = sorted((ROOT / 'src' / 'ax_web_inspector').rglob('*.py'))
    if not sources:
        raise ValueError('SOURCE_MISSING')
    with zipfile.ZipFile(path, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
        directories = {p.parent.relative_to(ROOT / 'src').as_posix() + '/' for p in sources}
        directories.add(WEB_ASSET.parent.as_posix() + '/')
        for directory in sorted(directories):
            archive.writestr(directory, b'')
        for source in sources:
            if source.name == 'build_profile.py':
                continue
            archive.write(source, source.relative_to(ROOT / 'src').as_posix())
        # Explicit POSIX member name avoids Windows ZipInfo.orig_filename
        # differences. Verify only after the writer has closed the central directory.
        archive.writestr(WEB_ASSET.as_posix(), html_bytes)
        archive.writestr('ax_web_inspector/build_profile.py', profile_text)
        archive.write(ROOT / 'packaging' / 'launcher.py', '__main__.py')
    with zipfile.ZipFile(path, 'r') as archive:
        if archive.namelist().count(WEB_ASSET.as_posix()) != 1 or any('\\' in name for name in archive.namelist()):
            raise ValueError('WEB_UI_ASSET_MISMATCH')
        if archive.read(WEB_ASSET.as_posix()) != html_bytes or archive.testzip() is not None:
            raise ValueError('WEB_UI_ASSET_MISMATCH')
    manifest = {'kind': 'DEVELOPMENT_SOURCE_ARCHIVE', 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                'runtime': runtime_inventory(), 'requires_installed_python_and_browser': True,
                'profile': profile, 'purchase_verified': False,
                'web_ui_asset': html_info, 'release_approved': False}
    (dest / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    return path


def _copy_lighthouse_modules(lighthouse_root, runtime):
    # Create the parent using a normal local path before entering the
    # Windows extended-length copy path. Never reuse an existing destination.
    destination = runtime / 'lighthouse'
    destination.mkdir(exist_ok=False)
    source_modules = str((lighthouse_root / 'node_modules').resolve(strict=True))
    target_modules = str(destination / 'node_modules')
    if os.name == 'nt':
        source_modules = '\\\\?\\' + source_modules
        target_modules = '\\\\?\\' + target_modules
    shutil.copytree(source_modules, target_modules)


def windows_build(parent, profile='DEVELOPMENT', *, chromium_dir=None, node_exe=None, lighthouse_root=None, notice_dir=None, chromium_notice_dir=None, runtime_lock_path=None, installed_chrome=False, axe_core_tarball=None):
    profile_text = profile_source(profile)
    if installed_chrome:
        profile_text += "BROWSER_SUPPLY = 'INSTALLED_CHROME'\n"
        if chromium_dir is not None or chromium_notice_dir is not None:
            raise ValueError('INSTALLED_CHROME_INPUT_CONFLICT')
        if not node_exe or not lighthouse_root:
            raise ValueError('INSTALLED_CHROME_RUNTIME_INPUTS_REQUIRED')
    if os.name != 'nt' or platform.machine().lower() not in ('amd64', 'x86_64'):
        raise ValueError('WINDOWS_X64_REQUIRED')
    inventory = runtime_inventory()
    if not all(inventory['dependencies'].values()):
        raise ValueError('APPROVED_LOCAL_DEPENDENCIES_REQUIRED')
    supplied = (node_exe, lighthouse_root) if installed_chrome else (chromium_dir, node_exe, lighthouse_root)
    expected_lock = None
    node_notice_preflight = None
    axe_preflight = None
    if axe_core_tarball is not None and not all(supplied):
        raise ValueError('AXE_TARBALL_RUNTIME_INPUTS_REQUIRED')
    if runtime_lock_path is not None:
        if not all(supplied):
            raise ValueError('RUNTIME_LOCK_INPUTS_REQUIRED')
        expected_lock = read_lock(runtime_lock_path, installed_chrome=True) if installed_chrome else read_lock(runtime_lock_path)
    if (notice_dir is not None or chromium_notice_dir is not None) and not all(supplied):
        raise ValueError('NOTICE_RUNTIME_INPUTS_REQUIRED')
    if any(supplied) and not all(supplied):
        raise ValueError('RUNTIME_INPUTS_INCOMPLETE')
    if all(supplied):
        node_exe, lighthouse_root = (Path(p).absolute() for p in (node_exe, lighthouse_root))
        check_source(lighthouse_root / 'node_modules')
        file_digest(node_exe)
        node_exe, lighthouse_root = (p.resolve(strict=True) for p in (node_exe, lighthouse_root))
        sources = [lighthouse_root / 'node_modules']
        if not installed_chrome:
            chromium_dir = Path(chromium_dir).absolute()
            check_source(chromium_dir)
            chromium_dir = chromium_dir.resolve(strict=True)
            sources.append(chromium_dir)
            if not (chromium_dir / 'chrome.exe').is_file():
                raise ValueError('RUNTIME_INPUT_INVALID')
        output_parent = Path(parent).resolve(strict=True)
        if any(output_parent.is_relative_to(root) for root in sources):
            raise ValueError('OUTPUT_INSIDE_RUNTIME_SOURCE')
        if not node_exe.is_file():
            raise ValueError('RUNTIME_INPUT_INVALID')
        if expected_lock is not None:
            if installed_chrome:
                verify_external_inputs(expected_lock[0], None, node_exe, installed_chrome=True)
            else:
                verify_external_inputs(expected_lock[0], chromium_dir, node_exe)
        node_notice_preflight = stage_node_notice(node_exe, validate_only=True)
        package_file = lighthouse_root / 'node_modules' / 'lighthouse' / 'package.json'
        try:
            package = json.loads(package_file.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            raise ValueError('LIGHTHOUSE_RUNTIME_INVALID') from None
        if not isinstance(package, dict) or package.get('version') != '13.7.0':
            raise ValueError('LIGHTHOUSE_VERSION_UNSUPPORTED')
        axe_preflight = prepare_axe_source(lighthouse_root / 'node_modules', axe_core_tarball)
        notice_dir = select_notice_source(lighthouse_root / 'node_modules', notice_dir)
        # Detect exact-version/hash conflicts before expensive build work.
        # Validation is read-only here; repeat against the newly copied bundle.
        if notice_dir is not None:
            stage_npm_notices(lighthouse_root / 'node_modules', notice_dir, validate_only=True)
        if chromium_notice_dir is not None:
            stage_chromium_notice(chromium_dir, chromium_notice_dir, validate_only=True)
    _, html_info = web_asset(ROOT / 'src')
    dest = _new_destination(parent, 'axwi-dev-windows')
    staging = dest / 'src' / 'ax_web_inspector'
    shutil.copytree(ROOT / 'src' / 'ax_web_inspector', staging, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    (staging / 'build_profile.py').write_text(profile_text, encoding='utf-8')
    html, staged_info = web_asset(dest / 'src')
    if staged_info != html_info:
        raise ValueError('WEB_UI_ASSET_MISMATCH')
    command = [sys.executable, '-m', 'PyInstaller', '--noconfirm', '--onedir', '--console',
               '--name', 'AXWebInspector-DEV', '--paths', str(dest/'src'),
               '--collect-all', 'playwright', '--recursive-copy-metadata', 'playwright', '--hidden-import', 'ax_web_inspector.build_profile',
               '--add-data', str(html) + os.pathsep + WEB_ASSET.parent.as_posix(), '--distpath', str(dest/'dist'),
               '--workpath', str(dest/'work'), '--specpath', str(dest),
               str(ROOT/'packaging'/'launcher.py')]
    try:
        subprocess.run(command, cwd=str(ROOT), check=True, timeout=600)
        exe = dest/'dist'/'AXWebInspector-DEV'/'AXWebInspector-DEV.exe'
        if not exe.is_file() or exe.stat().st_size < 2:
            raise ValueError('EXE_MISSING')
        with exe.open('rb') as f:
            if f.read(2) != b'MZ':
                raise ValueError('EXE_INVALID')
        verify_web_asset(exe.parent, html_info)
        if all(supplied):
            runtime = exe.parent / 'runtime'
            if not installed_chrome:
                shutil.copytree(chromium_dir, runtime / 'chromium')
            (runtime / 'node').mkdir(parents=True)
            shutil.copy2(node_exe, runtime / 'node' / 'node.exe')
            # Preserve available upstream notices without inventing rights approval.
            for name in ('LICENSE', 'LICENSE.txt', 'LICENSE.md', 'NOTICE', 'NOTICE.txt'):
                notice = node_exe.parent / name
                if notice.exists() or notice.is_symlink():
                    file_digest(notice)
                    shutil.copy2(notice, runtime / 'node' / name)
            _copy_lighthouse_modules(lighthouse_root, runtime)
        node_notice = (stage_node_notice(exe.parent / 'runtime' / 'node' / 'node.exe',
                                         expected_binary_sha256=node_notice_preflight['binary_sha256'])
                       if node_notice_preflight is not None else None)
        axe_source = stage_axe_source(exe.parent, axe_preflight) if axe_preflight is not None else None
        notice_stage = (stage_npm_notices(exe.parent / 'runtime' / 'lighthouse' / 'node_modules', notice_dir)
                        if notice_dir is not None else None)
        chromium_notice = (stage_chromium_notice(exe.parent / 'runtime' / 'chromium', chromium_notice_dir)
                           if chromium_notice_dir is not None else None)
        license_summary = write_inventory(exe.parent, installed_chrome=True) if installed_chrome else write_inventory(exe.parent)
        native_summary = (write_native_inventory(exe.parent, expected_lock=expected_lock, installed_chrome=True)
                          if installed_chrome else write_native_inventory(exe.parent, expected_lock=expected_lock))
        customer_guide = stage_customer_guide(exe.parent) if installed_chrome else None
        integrity = write_manifest(exe.parent)
        # This is a build candidate, not clean-machine or licensing proof.
        manifest = {'kind':'DEVELOPMENT_WINDOWS_BUILD', 'runtime':inventory,
                    'exe_sha256':hashlib.sha256(exe.read_bytes()).hexdigest(),
                    'profile':profile,'purchase_verified':False,
                    'release_approved':False,'clean_install_verified':False,
                    'runtime_inputs_copied':bool(all(supplied)), 'web_ui_asset':html_info,
                    'browser_supply':'INSTALLED_CHROME' if installed_chrome else 'DEVELOPMENT_CHROMIUM',
                    'chromium_bundled':bool(all(supplied) and not installed_chrome),
                    'external_browser_verified':False,
                    'bundle_integrity':integrity, 'license_evidence':license_summary,
                    'native_evidence':native_summary,
                    'npm_notice_stage':notice_stage, 'chromium_notice_stage':chromium_notice,
                    'node_notice_stage':node_notice, 'axe_source_access':axe_source, 'customer_guide':customer_guide}
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        failure = {'status':'BUILD_FAILED','release_approved':False}
        if isinstance(exc, ValueError) and str(exc) == 'RUNTIME_LOCK_MISMATCH':
            failure['reason'] = 'RUNTIME_LOCK_MISMATCH'
        (dest/'manifest.json').write_text(json.dumps(failure),encoding='utf-8')
        raise
    (dest/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    return exe


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['inventory','source','windows','verify'])
    parser.add_argument('--output')
    parser.add_argument('--profile',choices=PROFILES,default='DEVELOPMENT')
    parser.add_argument('--installed-chrome', action='store_true', help='Use customer-installed signed Chrome; do not bundle a browser')
    parser.add_argument('--chromium-dir')
    parser.add_argument('--node-exe')
    parser.add_argument('--lighthouse-root')
    parser.add_argument('--axe-core-tarball', help='Local official axe-core 4.14.1 npm tarball for pinned integrity and package byte comparison')
    parser.add_argument('--notice-dir', help='Local override for exact npm LICENSE files; reviewed versions use retained originals by default')
    parser.add_argument('--chromium-notice-dir', help='Local directory containing pinned chromium.LICENSE (158: source evidence only)')
    parser.add_argument('--runtime-lock', help='Independent expected runtime identity JSON (optional development build check)')
    parser.add_argument('--bundle', help='Existing onedir bundle to verify')
    parser.add_argument('--manifest-sha256', help='Optional expected hash from the separate build manifest')
    args=parser.parse_args(argv)
    if args.axe_core_tarball is not None and args.mode != 'windows':
        parser.error('--axe-core-tarball requires windows mode')
    if args.installed_chrome and args.mode != 'windows':
        parser.error('--installed-chrome requires windows mode')
    if (args.notice_dir or args.chromium_notice_dir) and args.mode != 'windows':
        parser.error('notice directory options require windows mode')
    if args.runtime_lock is not None and args.mode != 'windows':
        parser.error('runtime lock requires windows mode')
    try:
        if args.mode=='inventory':
            print(json.dumps(runtime_inventory(),indent=2));return 0
        if args.mode=='verify':
            if not args.bundle:parser.error('--bundle required')
            verified = verify_manifest(args.bundle, expected_sha256=args.manifest_sha256)
            print(json.dumps({'status':'BUNDLE_INTEGRITY_PASS', **verified}));return 0
        if not args.output:parser.error('--output required')
        path=source_archive(args.output,args.profile) if args.mode=='source' else windows_build(
            args.output,args.profile,chromium_dir=args.chromium_dir,node_exe=args.node_exe,
            lighthouse_root=args.lighthouse_root, notice_dir=args.notice_dir,
            chromium_notice_dir=args.chromium_notice_dir, runtime_lock_path=args.runtime_lock,
            installed_chrome=args.installed_chrome, axe_core_tarball=args.axe_core_tarball)
        print(json.dumps({'artifact':str(path),'release_approved':False}));return 0
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        reason = str(exc) if isinstance(exc, ValueError) and (str(exc).startswith(('AXE_', 'CUSTOMER_GUIDE_')) or str(exc) in ('RUNTIME_LOCK_INPUT_MISMATCH', 'RUNTIME_LOCK_MISMATCH', 'RUNTIME_LOCK_MODE_MISMATCH', 'INSTALLED_CHROME_INPUT_CONFLICT', 'INSTALLED_CHROME_RUNTIME_INPUTS_REQUIRED', 'INSTALLED_CHROME_BUNDLE_CONTAINS_BROWSER', 'NODE_NOTICE_BINARY_CHANGED', 'NODE_NOTICE_HASH_MISMATCH', 'NODE_NOTICE_EXISTING_CONFLICT')) else type(exc).__name__
        print(json.dumps({'status':'BUILD_FAILED','reason':reason,'release_approved':False}));return 2

if __name__=='__main__':
    raise SystemExit(main())
