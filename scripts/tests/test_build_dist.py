import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('build_dist', Path(__file__).resolve().parents[1] / 'build-dist.py')
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / 'repo'
        self.repo.mkdir()
        self.git('init', '-q')
        for name, data in {
            'config.default': 'const version = "2.0.1";',
            'index.php': '<?php echo "committed engine";',
            'res/create_struct.sql': 'CREATE TABLE example(id INT);',
            'res/create_procedures.sql': 'SELECT 1;',
            'config.php': 'private tracked configuration',
            'docker-compose.yml': 'dev tooling',
        }.items():
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(data)
        manifest = dict(version=1, files=['config.default', 'index.php', 'res/create_struct.sql', 'res/create_procedures.sql'], copies={})
        (self.repo / 'scripts').mkdir()
        (self.repo / 'scripts/release-files.json').write_text(json.dumps(manifest))
        self.git('add', '.')
        self.git('-c', 'user.name=Release Test', '-c', 'user.email=release@example.invalid', 'commit', '-qm', 'fixture')
        self.commit = self.git('rev-parse', 'HEAD').decode().strip()

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.repo), *args])

    def test_committed_allowlist_excludes_private_and_working_files(self):
        (self.repo / 'index.php').write_text('dirty working tree')
        (self.repo / '.env').write_text('private env')
        (self.repo / 'b').mkdir()
        (self.repo / 'b/upload.txt').write_text('user upload')
        files = release.source_files(self.repo, self.commit)
        self.assertEqual(files['index.php'], b'<?php echo "committed engine";')
        self.assertEqual(set(files), {'config.default', 'index.php', 'res/create_struct.sql', 'res/create_procedures.sql'})

    def test_tar_is_reproducible_and_permissions_are_normalized(self):
        files = {'index.php': b'engine'}
        first = release.archive_bytes('kotoba-2.0.1', files, 1234567890)
        self.assertEqual(first, release.archive_bytes('kotoba-2.0.1', files, 1234567890))
        with tarfile.open(fileobj=io.BytesIO(first)) as tar:
            for entry in tar:
                self.assertEqual(entry.mtime, 1234567890)
                self.assertEqual(entry.uid, 0)
                self.assertEqual(entry.gid, 0)
                self.assertEqual(entry.mode, 0o755 if entry.isdir() else 0o644)
            self.assertTrue(tar.getmember('kotoba-2.0.1/sessions').isdir())

    def test_dependency_checksum_failure(self):
        info = release.DEPENDENCIES['Smarty']
        cache = self.root / 'cache'
        cache.mkdir()
        (cache / info['archive']).write_bytes(b'corrupt')
        with self.assertRaisesRegex(ValueError, 'checksum mismatch'):
            release.dependency_archive(info, cache)

    def test_dependency_path_traversal_and_symlinks_rejected(self):
        info = release.DEPENDENCIES['Smarty']
        for path, link in [('smarty-3.1.48/libs/../../escape', False), ('smarty-3.1.48/libs/link', True)]:
            archive = io.BytesIO()
            with tarfile.open(fileobj=archive, mode='w:gz') as tar:
                entry = tarfile.TarInfo(path)
                if link:
                    entry.type = tarfile.SYMTYPE
                    entry.linkname = '/outside'
                tar.addfile(entry)
            with self.assertRaises(ValueError):
                release.dependency_files('Smarty', info, archive.getvalue())

    def test_build_metadata_checksums_licenses_and_repeat(self):
        dependencies = {}
        cache = self.root / 'cache'
        cache.mkdir()
        for name, original in release.DEPENDENCIES.items():
            info = dict(original)
            archive = io.BytesIO()
            with tarfile.open(fileobj=archive, mode='w:gz') as tar:
                for suffix in ['LICENSE', info['prefix'] + 'runtime.php']:
                    data = suffix.encode()
                    entry = tarfile.TarInfo(info['root'] + '/' + suffix)
                    entry.size = len(data)
                    tar.addfile(entry, io.BytesIO(data))
            data = archive.getvalue()
            info['sha256'] = hashlib.sha256(data).hexdigest()
            (cache / info['archive']).write_bytes(data)
            dependencies[name] = info
        first, second = self.root / 'first', self.root / 'second'
        with patch.object(release, 'DEPENDENCIES', dependencies):
            release.build(self.repo, 'HEAD', first, cache)
            release.build(self.repo, 'HEAD', second, cache)
        for path in first.iterdir():
            self.assertEqual(path.read_bytes(), (second / path.name).read_bytes())
        metadata = json.loads((first / 'release.json').read_text())
        self.assertEqual(metadata['commit'], self.commit)
        archive = first / 'kotoba-2.0.1.tar.gz'
        self.assertEqual(metadata['artifacts'][archive.name]['sha256'], release.digest(archive.read_bytes()))
        for line in (first / 'SHA256SUMS').read_text().splitlines():
            expected, name = line.split('  ')
            self.assertEqual(expected, release.digest((first / name).read_bytes()))
        with tarfile.open(archive) as tar:
            build = json.load(tar.extractfile('kotoba-2.0.1/BUILD.json'))
            for name, expected in build['files_sha256'].items():
                self.assertEqual(expected, release.digest(tar.extractfile('kotoba-2.0.1/' + name).read()))
            self.assertIn('THIRD-PARTY/Smarty-LICENSE', build['files_sha256'])
            self.assertIn('THIRD-PARTY/PHPTAL-LICENSE', build['files_sha256'])
