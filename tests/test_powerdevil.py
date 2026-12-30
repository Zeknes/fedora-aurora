import configparser
import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / 'packages/powerdevil'


class PowerdevilPackageTests(unittest.TestCase):
    def test_sources_pin_powerdevil_and_spec_declares_external_backlight_patch(self):
        pins = json.loads((ROOT / 'sources.json').read_text())
        self.assertIn('powerdevil', pins)
        pin = pins['powerdevil']
        self.assertEqual(pin['version'], '6.8.4')
        self.assertEqual(pin['archive_file'], 'powerdevil-6.8.4.tar.xz')
        self.assertEqual(pin['archive_root'], 'powerdevil-6.8.4')
        self.assertRegex(pin['commit'], r'^[0-9a-f]{40}$')
        self.assertRegex(pin['sha256'], r'^[0-9a-f]{64}$')

        spec = (PKG / 'powerdevil.spec').read_text()
        self.assertRegex(spec, r'(?m)^Name:\s+powerdevil$')
        self.assertRegex(spec, r'(?m)^Version:\s+6\.8\.4$')
        self.assertIn('0001-external-drm-connector-backlight.patch', spec)
        self.assertTrue((PKG / '0001-external-drm-connector-backlight.patch').is_file())
        self.assertIn('0002-backlight-skip-disconnected-connector-edid-retries.patch', spec)
        self.assertTrue((PKG / '0002-backlight-skip-disconnected-connector-edid-retries.patch').is_file())
        self.assertRegex(spec, r'(?m)^BuildRequires:\s+qt6-qtbase-devel >= 6\.12$')
        self.assertRegex(spec, r'(?m)^BuildRequires:\s+qt6-qtbase-private-devel >= 6\.12$')

    def test_external_backlight_patches_avoid_model_gating_and_check_kauth_bounds(self):
        patch0 = (PKG / '0001-external-drm-connector-backlight.patch').read_text()
        patch1 = (PKG / '0002-backlight-skip-disconnected-connector-edid-retries.patch').read_text()
        self.assertIn('DEVTYPE=drm_connector', patch0)
        self.assertIn('O_NOFOLLOW', patch0)
        self.assertIn('S_ISREG', patch0)
        self.assertIn('backlightexternaltest', patch0)
        self.assertIn('isConnectorDisconnected', patch1)
        self.assertIn('readConnectorEdidFromPath', patch1)
        # No chip/board/model-specific gating in production sysfs/helper logic.
        for patch in (patch0, patch1):
            production_parts = patch.split('diff --git a/daemon/', 1)[1]
            for forbidden in ('dcp-DP-', 'apple-panel-bl', 'StudioDisplay'):
                self.assertNotIn(forbidden, production_parts)

    def test_aurora_forks_excludes_fedora_powerdevil_build(self):
        override = configparser.ConfigParser(interpolation=None)
        override.read(ROOT / 'packages/aurora-repos/aurora-forks.repo')
        for section in ('fedora', 'updates*'):
            names = override[section]['excludepkgs'].split()
            self.assertIn('powerdevil', names)
            self.assertEqual(names, sorted(set(names)))


if __name__ == '__main__':
    unittest.main()
