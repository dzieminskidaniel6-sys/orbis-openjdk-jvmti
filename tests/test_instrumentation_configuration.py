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
