#!/usr/bin/env python3
"""Keep the Orbis JVMTI feature and java.instrument runtime module aligned."""

import hashlib
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class InstrumentationConfigurationTests(unittest.TestCase):
    def test_build_config_enables_jvmti_for_every_supported_jdk(self):
        builder = (ROOT / 'build.py').read_text()
        feature_tokens = re.findall(r"'([^']*(?:jvmti)[^']*)'", builder)
        self.assertGreaterEqual(len(feature_tokens), 2)
        for features in feature_tokens:
            tokens = set(features.split(','))
            self.assertIn('jvmti', tokens)
            self.assertNotIn('-jvmti', tokens)

    def test_export_images_include_instrument_module_and_native_library(self):
        profiles = (ROOT / 'common/orbis-export/tools/orbis_native_modules.py').read_text()
        self.assertRegex(profiles, r"SERVER_MODULES\s*=\s*\([^)]*'instrument'")
        for version in ('17', '21', '25'):
            makefile = (ROOT / f'versions/{version}/orbis-export/Makefile').read_text()
            runtime_line = next(line for line in makefile.splitlines() if line.startswith('RUNTIME_MODULES ?='))
            self.assertIn('java.instrument', runtime_line)
        configure_25 = (ROOT / 'versions/25/orbis-export/configure-orbis.sh').read_text()
        self.assertIn('jvmti', configure_25)
        self.assertNotIn('-jvmti', configure_25)

    def test_native_link_order_includes_instrument_with_jli_objects(self):
        for version in ('17', '21', '25'):
            builder = (ROOT / f'versions/{version}/orbis-export/tools/build_native_modules.py').read_text()
            with self.subTest(version=version):
                self.assertIn("('instrument', ['java', 'jvm'])", builder)
                self.assertLess(builder.index("('java', ['jvm'])"),
                                builder.index("('instrument', ['java', 'jvm'])"))
                self.assertLess(builder.index("('instrument', ['java', 'jvm'])"),
                                builder.index("('net', ['java', 'jvm'])"))
                self.assertIn("elif name == 'instrument':", builder)
                self.assertIn("support/native/java.instrument", builder)
                self.assertIn("support/native/java.base/libjli", builder)
                self.assertIn("'parse_manifest.o'", builder)
                self.assertIn("'jli_util.o'", builder)
                self.assertNotIn("java_md.o", builder)
                self.assertNotIn("wildcard.o", builder)

    def test_jvmti_weak_hook_is_disabled_on_orbis(self):
        for version in ('17', '21', '25'):
            patch = (ROOT / f'patches/{version}/0001-orbis-port.patch').read_text()
            self.assertIn('defined(ORBIS)', patch, f'JDK {version} disables Forte hook on Orbis')
        policy = json.loads((ROOT / 'common/orbis-export/tools/orbis_native_policy.json').read_text())
        entry = {item['symbol']: item for item in policy['operations']}['collector_func_load']
        self.assertEqual(entry['classification'], 'deferred-unreachable')
        self.assertEqual(entry['route'], 'deferred')
        self.assertIn('disabled', entry['evidence'].lower())
        self.assertIn('no call/import', entry['evidence'].lower())
        self.assertIn('src/hotspot/share/prims/forte.cpp', entry['source_globs'])

    def test_jvmti_patch_updates_exact_source_tree_hashes(self):
        lock = json.loads((ROOT / 'versions.lock.json').read_text())
        expected = {'17': 'a4627083c628544788743aec15a1000adac2fe9f',
                    '21': 'ec86db3163dab645eda6651adae6ff434c14fbea',
                    '25': 'ba89cb8c09192b7616bae2ec3b3ea1d766924351'}
        for version, tree in expected.items():
            spec = lock['versions'][version]
            self.assertNotIn('source_tree_exceptions', spec)
            self.assertEqual(spec['expected_source_tree']['src'], tree)
            self.assertTrue(spec['patches'], version)
            for patch in spec['patches']:
                self.assertEqual(hashlib.sha256((ROOT / patch['file']).read_bytes()).hexdigest(), patch['sha256'])

    def test_locked_export_inputs_match_their_sha256_records(self):
        lock = json.loads((ROOT / 'versions.lock.json').read_text())
        for version, spec in lock['versions'].items():
            for item in [*spec['patches'], *spec['export_files'].values()]:
                path = ROOT / item['file']
                with self.subTest(version=version, file=item['file']):
                    self.assertEqual(
                        hashlib.sha256(path.read_bytes()).hexdigest(), item['sha256'])


if __name__ == '__main__':
    unittest.main()
