#!/usr/bin/env python3
"""Build a reproducible install package from an explicit committed file list."""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
DEPENDENCIES = {
    'Smarty': {
        'version': '3.1.48',
        'url': 'https://codeload.github.com/smarty-php/smarty/tar.gz/refs/tags/v3.1.48',
        'sha256': '6a8a7d35b9be33c3a9fcf70df8a3b3652f0388f8015dda259ed04ff49fe38b4c',
        'archive': 'smarty-3.1.48.tar.gz', 'root': 'smarty-3.1.48',
        'prefix': 'libs/', 'destination': 'smarty/libs/',
    },
    'PHPTAL': {
        'version': '1.6.0',
        'url': 'https://codeload.github.com/phptal/PHPTAL/tar.gz/refs/tags/1.6.0',
        'sha256': 'f2480924c51045407ddc63761528e8b993508bcb5da2796d80ea3ab19d93b8d1',
        'archive': 'phptal-1.6.0.tar.gz', 'root': 'PHPTAL-1.6.0',
        'prefix': 'classes/', 'destination': 'lib/',
    },
}
RUNTIME_DIRS = [
    'sessions', 'log', 'stat', 'latexcache', 'shi',
    'smarty/kotoba/templates_c/locale/eng', 'smarty/kotoba/templates_c/locale/rus',
    'smarty/kotoba/cache/eng', 'smarty/kotoba/cache/rus',
    'smarty/kotoba/config/eng', 'smarty/kotoba/config/rus',
]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git(repo, *args):
    return subprocess.check_output(['git', '-C', str(repo), *args])


def relative(name):
    path = PurePosixPath(name)
    if not name or path.is_absolute() or '..' in path.parts or '\\' in name:
        raise ValueError(f'Unsafe package path: {name}')
    return path.as_posix()


def source_files(repo, commit):
    manifest = json.loads(git(repo, 'show', f'{commit}:scripts/release-files.json'))
    if manifest['version'] != 1:
        raise ValueError('Unsupported release file list')
    mapping = {relative(name): relative(name) for name in manifest['files']}
    for source, destination in manifest['copies'].items():
        source, destination = relative(source), relative(destination)
        if source in mapping or destination in mapping.values():
            raise ValueError('Duplicate package path')
        mapping[source] = destination
    contents = {}
    archive = git(repo, 'archive', '--format=tar', commit, '--', *mapping)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        for entry in tar:
            if entry.isdir():
                continue
            if not entry.isfile():
                raise ValueError(f'Non-regular source file: {entry.name}')
            if entry.name not in mapping:
                raise ValueError(f'Unlisted source file: {entry.name}')
            contents[mapping[entry.name]] = tar.extractfile(entry).read()
    if set(contents) != set(mapping.values()):
        raise ValueError('Incomplete release sources')
    return contents


def dependency_archive(info, cache):
    cache.mkdir(parents=True, exist_ok=True)
    path = cache / info['archive']
    if not path.exists():
        with urllib.request.urlopen(info['url'], timeout=120) as response:
            data = response.read()
        if digest(data) != info['sha256']:
            raise ValueError('Dependency download checksum mismatch')
        with tempfile.NamedTemporaryFile(dir=cache, delete=False) as stream:
            stream.write(data)
            temporary = Path(stream.name)
        temporary.replace(path)
    data = path.read_bytes()
    if digest(data) != info['sha256']:
        raise ValueError(f'Dependency checksum mismatch: {path.name}')
    return data


def dependency_files(name, info, archive):
    contents = {}
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        for entry in tar:
            member = relative(entry.name)
            if not member.startswith(info['root'] + '/'):
                if member == info['root']:
                    continue
                raise ValueError('Unexpected dependency archive root')
            suffix = member[len(info['root']) + 1:]
            destination = None
            if suffix == 'LICENSE':
                destination = f'THIRD-PARTY/{name}-LICENSE'
            elif suffix.startswith(info['prefix']):
                destination = info['destination'] + suffix[len(info['prefix']):]
            if destination and not entry.isdir():
                if not entry.isfile():
                    raise ValueError('Non-regular dependency file')
                destination = relative(destination)
                if destination in contents:
                    raise ValueError('Duplicate dependency file')
                contents[destination] = tar.extractfile(entry).read()
    if f'THIRD-PARTY/{name}-LICENSE' not in contents:
        raise ValueError('Missing dependency license')
    return contents


def archive_bytes(name, files, epoch):
    directories = set(RUNTIME_DIRS)
    for file in files:
        directories.update(str(p) for p in PurePosixPath(file).parents if str(p) != '.')
    for folder in list(directories):
        directories.update(str(p) for p in PurePosixPath(folder).parents if str(p) != '.')
    output = io.BytesIO()
    with gzip.GzipFile(fileobj=output, mode='wb', filename='', mtime=epoch, compresslevel=9) as compressed:
        with tarfile.open(fileobj=compressed, mode='w', format=tarfile.PAX_FORMAT) as tar:
            for path in [''] + sorted(directories):
                entry = tarfile.TarInfo(name + ('/' + path if path else ''))
                entry.type = tarfile.DIRTYPE
                entry.mode = 0o755
                entry.mtime = epoch
                tar.addfile(entry)
            for path, data in sorted(files.items()):
                entry = tarfile.TarInfo(name + '/' + relative(path))
                entry.mode = 0o644
                entry.mtime = epoch
                entry.size = len(data)
                tar.addfile(entry, io.BytesIO(data))
    return output.getvalue()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode()


def build(repo, ref, output, cache):
    commit = git(repo, 'rev-parse', f'{ref}^{{commit}}').decode().strip()
    epoch = int(git(repo, 'show', '-s', '--format=%ct', commit))
    files = source_files(repo, commit)
    match = re.search(rb'const version = "(\d+\.\d+\.\d+)";', files['config.default'])
    if not match:
        raise ValueError('Missing engine version')
    version = match[1].decode()
    for name, info in DEPENDENCIES.items():
        extra = dependency_files(name, info, dependency_archive(info, cache))
        if set(extra) & set(files):
            raise ValueError('Dependency overwrites engine source')
        files.update(extra)
    schemas = {name: digest(files[name]) for name in ['res/create_struct.sql', 'res/create_procedures.sql']}
    metadata = dict(format_version=1, project='Kotoba', version=version, tag='v' + version,
                    commit=commit, source_date_epoch=epoch, schema_sha256=schemas,
                    dependencies={name: {key: info[key] for key in ['version', 'url', 'sha256']}
                                  for name, info in DEPENDENCIES.items()})
    files['BUILD.json'] = json_bytes(dict(metadata, files_sha256={name: digest(data) for name, data in sorted(files.items())}))
    name = 'kotoba-' + version
    archive = archive_bytes(name, files, epoch)
    release = json_bytes(dict(metadata, artifacts={name + '.tar.gz': dict(sha256=digest(archive), bytes=len(archive))}))
    checksums = f'{digest(archive)}  {name}.tar.gz\n{digest(release)}  release.json\n'.encode()
    output.mkdir(parents=True, exist_ok=True)
    # Finish all validation before publishing any output files.
    for filename, data in [(name + '.tar.gz', archive), ('release.json', release), ('SHA256SUMS', checksums)]:
        with tempfile.NamedTemporaryFile(dir=output, delete=False) as stream:
            stream.write(data)
            temporary = Path(stream.name)
        temporary.replace(output / filename)
    print(f'Kotoba {version}, commit {commit}: {len(files)} files, {len(archive)} bytes')
    return metadata


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ref', default='HEAD', help='Committed revision to package')
    parser.add_argument('--output', type=Path, default=ROOT / 'dist')
    parser.add_argument('--cache', type=Path, default=ROOT / 'dist/.cache')
    args = parser.parse_args()
    build(ROOT, args.ref, args.output.resolve(), args.cache.resolve())
