"""Chromium: Fedora's recipe with VA-API enabled on aarch64 for Apple AVD."""
import configparser
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / 'packages' / 'chromium'
_spec = importlib.util.spec_from_file_location('importer', ROOT / 'scripts/import-fedora-chromium.py')
importer = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(importer)

FEDORA_SPEC = """\
%global use_vaapi 1
%global use_v4l2_codec 0
%ifarch aarch64
%if 0%{?fedora} >= 36
%global use_vaapi 0
%global use_v4l2_codec 1
%endif
%endif
%global userestrictedapikeys 0
%global useapikey 1
%global enable_debug 1
%if %{useapikey}
%global api_key EXAMPLE_FEDORA_KEY
%else
%global api_key %nil
%endif
%if %{userestrictedapikeys}
%global default_client_id 12345.apps.googleusercontent.com
%global default_client_secret EXAMPLE_FEDORA_SECRET
%global chromoting_client_id 12345-abc.apps.googleusercontent.com
%else
%global default_client_id %nil
%global default_client_secret %nil
%global chromoting_client_id %nil
%endif
Version: 159.0.8154.112
Release: 1%{?dist}

%description
Chromium
%changelog
* Mon Dec 21 2026 Fedora Packager <p@example.invalid> - 159.0.8154.112-1
- Update
"""

FEDORA_CONF = """\
case "$GRAPHIC_DRIVER" in
   *)
      ENABLE_FEATURES+=",AcceleratedVideoEncoder"
      ;;
esac
"""


class ChromiumRecipeTests(unittest.TestCase):
    def test_spec_edit_enables_vaapi_on_aarch64_disables_debuginfo_and_marks_heavy(self):
        text = importer.edit_spec(FEDORA_SPEC, '0' * 40, 'Wed Dec 30 2026')
        self.assertTrue(text.startswith('# aurora-builder: heavy\n'))
        self.assertIn('Release: 1%{?dist}.aurora1\n', text)
        self.assertIn('%global enable_debug 0\n', text)
        self.assertIn('%global useapikey 0\n', text)
        self.assertNotIn('EXAMPLE_FEDORA_KEY', text)
        self.assertNotIn('EXAMPLE_FEDORA_SECRET', text)
        self.assertNotIn('apps.googleusercontent.com', text)
        self.assertIn(
            '%ifarch aarch64\n%if 0%{?fedora} >= 36\n%global use_vaapi 1\n%global use_v4l2_codec 0\n%endif\n%endif',
            text,
        )
        self.assertIn(
            '* Wed Dec 30 2026 Zeknes <zeknes@163.com> - 159.0.8154.112-1.aurora1\n',
            text,
        )

    def test_spec_edit_refuses_unknown_recipe(self):
        for old, new in [
            ('%global use_vaapi 0\n%global use_v4l2_codec 1\n', ''),
            ('%global enable_debug 1\n', ''),
            ('%global useapikey 1\n', ''),
            ('%global api_key EXAMPLE_FEDORA_KEY\n', ''),
            ('%global default_client_secret EXAMPLE_FEDORA_SECRET\n', ''),
            ('Release: 1%{?dist}', 'Release: 1'),
        ]:
            with self.subTest(removed=old), self.assertRaises(SystemExit):
                importer.edit_spec(FEDORA_SPEC.replace(old, new), '0' * 40, 'Wed Dec 30 2026')

    def test_conf_edit_adds_vulkan_vaapi_and_vbr_flags(self):
        text = importer.edit_conf(FEDORA_CONF)
        self.assertIn(
            'ENABLE_FEATURES+=",AcceleratedVideoEncoder,ChromeOSHWVBREncoding,VaapiIgnoreDriverChecks"',
            text,
        )

    def test_conf_edit_refuses_unknown_conf(self):
        with self.assertRaises(SystemExit):
            importer.edit_conf('ENABLE_FEATURES=""\n')

    def test_imported_recipe_is_heavy_with_aarch64_vaapi_and_lookaside(self):
        for spec_path in (PACKAGE / 'chromium.spec', PACKAGE / 'f45' / 'chromium.spec'):
            with self.subTest(spec=spec_path.relative_to(ROOT).as_posix()):
                spec = spec_path.read_text()
                self.assertTrue(spec.startswith('# aurora-builder: heavy\n'))
                self.assertRegex(spec, r'(?m)^Release:\s+\d+%\{\?dist\}\.aurora\d+$')
                self.assertIn('%global enable_debug 0\n', spec)
                self.assertIn('%global useapikey 0\n', spec)
                self.assertNotIn('AIza', spec)
                self.assertNotIn('apps.googleusercontent.com', spec)
                for macro in ('api_key', 'default_client_id', 'default_client_secret', 'chromoting_client_id'):
                    values = re.findall(rf'(?m)^%global {macro} (\S+)', spec)
                    self.assertTrue(values, macro)
                    self.assertEqual(set(values), {'%nil'}, macro)
                self.assertIn(
                    '%ifarch aarch64\n%if 0%{?fedora} >= 36\n%global use_vaapi 1\n'
                    '%global use_v4l2_codec 0\n%endif\n%endif',
                    spec,
                )
        conf_path = PACKAGE / 'chromium.conf'
        conf = conf_path.read_text()
        self.assertIn('VaapiIgnoreDriverChecks', conf)
        self.assertIn('ChromeOSHWVBREncoding', conf)
        subprocess.run(['bash', '-n', str(conf_path)], check=True)
        # Verify the evaluated Wayland flags include VA-API decode, encode, and Borealis checks.
        evaluated = subprocess.check_output(
            [
                'bash', '-c',
                'systemd-detect-virt() { echo none; }; '
                'WAYLAND_DISPLAY=wayland-0; '
                f'source "{conf_path}"; '
                'printf "%s" "$CHROMIUM_FLAGS"',
            ],
            text=True,
        )
        for feature in (
            'AcceleratedVideoDecodeLinuxGL',
            'AcceleratedVideoDecodeLinuxZeroCopyGL',
            'AcceleratedVideoEncoder',
            'ChromeOSHWVBREncoding',
            'VaapiIgnoreDriverChecks',
        ):
            self.assertIn(feature, evaluated)
        for directory in (PACKAGE, PACKAGE / 'f45'):
            pin = json.loads((directory / 'distgit.json').read_text())
            self.assertRegex(pin['commit'], r'^[0-9a-f]{40}$')
            self.assertEqual(pin['repository'], importer.REPOSITORY)
        for line in (PACKAGE / 'sources').read_text().splitlines():
            self.assertRegex(line, r'^SHA512 \([A-Za-z0-9._+-]+\) = [0-9a-f]{128}$')
        self.assertTrue(os.access(PACKAGE / 'chromium-browser.sh', os.X_OK))
        self.assertFalse(os.access(PACKAGE / 'chromium.spec', os.X_OK))

    def test_aurora_forks_excludes_fedora_chromium_builds(self):
        override = configparser.ConfigParser(interpolation=None)
        override.read(ROOT / 'packages/aurora-repos/aurora-forks.repo')
        expected = (
            'chromedriver',
            'chromium',
            'chromium-common',
            'chromium-headless',
            'chromium-qt5-ui',
            'chromium-qt6-ui',
        )
        for section in ('fedora', 'updates*'):
            names = override[section]['excludepkgs'].split()
            for pkg in expected:
                self.assertIn(pkg, names, f'{section}: missing {pkg}')

    def test_tracker_follows_both_fedora_branches(self):
        workflow = (ROOT / '.github/workflows/track-chromium.yml').read_text()
        self.assertIn('scripts/import-fedora-chromium.py', workflow)
        # Merging waits for both releases' packages, and rpms.yml builds only
        # Fedora 45 unless asked, so every dispatch must name both.
        self.assertIn('for want in rpm-chromium rpm-f45-chromium', workflow)
        dispatches = [line for line in workflow.splitlines() if 'gh workflow run rpms.yml' in line]
        self.assertEqual(len(dispatches), 4)
        for line in dispatches:
            self.assertTrue(line.endswith("-f packages=chromium -f releases='44 45'"), line)
        self.assertTrue(any('--ref main ' in line for line in dispatches))
        self.assertIn('git merge -q --no-ff', workflow)
        self.assertEqual(importer.RELEASES, {44: 'f44', 45: 'f45'})

    def test_tracker_pull_request_ignores_unrelated_proposal_failures(self):
        workflow = (ROOT / '.github/workflows/track-chromium.yml').read_text()
        self.assertIn(
            "- name: Import Fedora's current Chromium\n"
            "        id: import\n"
            "        run: |",
            workflow,
        )
        self.assertIn(
            "- name: Merge a proposal that passed\n"
            "        id: merge\n"
            "        if: github.event_name != 'pull_request'",
            workflow,
        )
        self.assertIn(
            "- name: Propose Fedora's current Chromium\n"
            "        env:",
            workflow,
        )
        self.assertIn(
            'git merge -q --no-edit -X theirs "$main" -m "Merge main into $branch"',
            workflow,
        )
        self.assertIn(
            "if: steps.merge.outputs.failed == '1' && github.event_name != 'pull_request'",
            workflow,
        )


if __name__ == '__main__':
    unittest.main()
