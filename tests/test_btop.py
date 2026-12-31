import configparser
import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / 'packages/btop'


class BtopPackageTests(unittest.TestCase):
    def test_sources_pin_btop_and_spec_declares_apple_silicon_series_and_caps(self):
        pins = json.loads((ROOT / 'sources.json').read_text())
        self.assertIn('btop', pins)
        pin = pins['btop']
        self.assertEqual(pin['version'], '1.4.8')
        self.assertEqual(pin['archive_file'], 'btop-1.4.8.tar.gz')
        self.assertEqual(pin['archive_root'], 'btop-1.4.8')
        self.assertRegex(pin['commit'], r'^[0-9a-f]{40}$')
        self.assertRegex(pin['sha256'], r'^[0-9a-f]{64}$')

        spec = (PKG / 'btop.spec').read_text()
        self.assertRegex(spec, r'(?m)^Name:\s+btop$')
        self.assertRegex(spec, r'(?m)^Version:\s+1\.4\.8$')
        self.assertRegex(spec, r'(?m)^Release:\s+1%\{\?dist\}\.aurora$')
        for patch in (
            '0001-linux-aarch64-gpu-support-intel-guard.patch',
            '0002-linux-agx-gpu-collector.patch',
            '0003-linux-aurora-drm-bandwidth.patch',
            '0004-linux-apple-ane.patch',
            '0005-linux-agx-telemetry.patch',
            '0006-linux-dram-bandwidth-steady.patch',
            '0007-linux-dram-bandwidth-meter.patch',
            '0008-linux-dram-bandwidth-rated.patch',
            '0009-linux-dram-perf-pmu.patch',
        ):
            self.assertIn(patch, spec)
            self.assertTrue((PKG / patch).is_file(), f'missing {patch}')

        check_section = spec.split('%check', 1)[1].split('%files', 1)[0]
        self.assertIn('btop_test aurora_test ane_test', check_section)
        self.assertIn('%ctest', check_section)

        files_section = spec.split('%files', 1)[1].split('%changelog', 1)[0]
        self.assertRegex(files_section, r'(?m)^%caps\(cap_perfmon=ep\)\s+%\{_bindir\}/%\{name\}$')

    def test_provenance_records_fedora_spec_and_alarm_reference(self):
        prov = json.loads((PKG / 'provenance.json').read_text())
        self.assertEqual(prov['fedora_spec_url'], 'https://src.fedoraproject.org/rpms/btop/raw/f45/f/btop.spec')
        self.assertRegex(prov['fedora_spec_sha256'], r'^[0-9a-f]{64}$')
        self.assertIn('alarm-aurora', prov['upstream_mapping_reference'])
        self.assertIn('cap_perfmon', prov['adaptations'])

    def test_aurora_forks_excludes_fedora_btop_build(self):
        override = configparser.ConfigParser(interpolation=None)
        override.read(ROOT / 'packages/aurora-repos/aurora-forks.repo')
        for section in ('fedora', 'updates*'):
            names = override[section]['excludepkgs'].split()
            self.assertIn('btop', names)


if __name__ == '__main__':
    unittest.main()
