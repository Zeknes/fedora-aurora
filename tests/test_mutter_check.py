"""Run Fedora 45 Mutter's %check selection with a synthetic Meson inventory."""
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
MUTTER_F45 = ROOT / 'packages/mutter/f45'
SPEC = (MUTTER_F45 / 'mutter.spec').read_text()
CHECK = SPEC.split('\n%check\n', 1)[1].split('\n%files', 1)[0]
EXCLUDED = ['input-capture', 'wayland-keyboard', 'sloppy-focus-auto-raise',
            'closed-transient-no-input-parents-queued-default-focus-destroyed',
            'map-after-headless', 'map-fixed-size']


class MutterCheckTests(unittest.TestCase):
    def run_check(self, names, list_status=0, test_status=0):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        if not list_status:
            (root / 'build/meson-logs').mkdir(parents=True)
            (root / 'build/meson-logs/testlog.txt').write_text('fixture')
        (root / 'inventory').write_text(''.join(f'core - mutter:{name}\n' for name in names))
        # xvfb-run would invoke Meson again. Record the selected names at that boundary.
        stubs = """
meson() {
    [[ ${!#} == --list ]] || return 2
    echo "$XDG_RUNTIME_DIR" > runtime
    cat inventory
    return "$LIST_STATUS"
}
xvfb-run() {
    while [[ $# -gt 0 && $1 != --num-processes ]]; do shift; done
    shift 2
    printf '%s\\n' "$@" > executed
    return "$TEST_STATUS"
}
"""
        script = CHECK.replace('%{_topdir}', '.').replace('%{_vpath_builddir}', 'build')
        env = dict(os.environ, TMPDIR=str(root), LIST_STATUS=str(list_status), TEST_STATUS=str(test_status))
        result = subprocess.run(['bash', '-ec', stubs + script], cwd=root, env=env,
                                text=True, capture_output=True)
        return root, result

    def test_only_exact_exclusions_are_removed_and_inventory_is_retained(self):
        names = ['map-fixed-size-other', 'workspace-maximized']
        root, result = self.run_check(EXCLUDED + names)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((root / 'executed').read_text().splitlines(), names)
        logs, = root.glob('test-logs.*')
        self.assertCountEqual((logs / 'excluded.txt').read_text().splitlines(), EXCLUDED)
        self.assertEqual((logs / 'selected.txt').read_text().splitlines(), names)

    def test_partial_inventory_cannot_pass_even_if_all_exclusions_were_listed(self):
        root, result = self.run_check(EXCLUDED + ['one-test'], list_status=7)
        self.assertEqual(result.returncode, 7, result.stderr)
        self.assertFalse((root / 'executed').exists())
        self.assertFalse(Path((root / 'runtime').read_text().strip()).exists())

    def test_empty_selection_does_not_run_the_default_suite(self):
        root, result = self.run_check(EXCLUDED)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((root / 'executed').exists())

    def test_stale_exclusion_fails_before_running_tests(self):
        root, result = self.run_check(EXCLUDED[1:] + ['one-test'])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('input-capture no longer exists', result.stderr)
        self.assertFalse((root / 'executed').exists())

    def test_failure_of_a_selected_test_still_fails_the_build(self):
        root, result = self.run_check(EXCLUDED + ['one-test'], test_status=9)
        self.assertEqual(result.returncode, 9, result.stderr)
        self.assertEqual((root / 'executed').read_text(), 'one-test\n')
        log, = root.glob('test-logs.*/testlog.txt')
        self.assertEqual(log.read_text(), 'fixture')

    def test_f45_keeps_upstream_check_alive_timeout_default(self):
        # fedora-aurora#430: F45 mutter must keep upstream's 5000 ms
        # check-alive-timeout default (matching F44, ALARM, and NixOS) rather
        # than carrying a global 20 s override that hides hung windows.
        patches = re.findall(r'^Patch\d+:\s+(\S+)', SPEC, re.M)
        self.assertIn('0047-wayland-activation-Add-honor-activation-focus-to-foc.patch', patches)
        self.assertNotIn('0048-prefs-Default-check-alive-timeout-to-20-seconds.patch', patches)
        self.assertFalse((MUTTER_F45 / '0048-prefs-Default-check-alive-timeout-to-20-seconds.patch').exists())
        for name in patches:
            patch_path = MUTTER_F45 / name
            if not patch_path.is_file():
                patch_path = MUTTER_F45.parent / name
            self.assertTrue(patch_path.is_file(), f'missing patch {name}')
            text = patch_path.read_text()
            self.assertNotRegex(
                text,
                r'(?m)^[+-].*\bcheck_alive_timeout\s*=',
                f'{name} must not override check_alive_timeout',
            )
            for hunk in re.split(r'(?m)^diff --git ', text):
                if hunk.startswith('a/data/org.gnome.mutter.gschema.xml'):
                    self.assertNotRegex(
                        hunk,
                        r'(?ms)name="check-alive-timeout"(?:(?!</key>).)*?\n[+-]\s*<default>',
                        f'{name} must not override check-alive-timeout schema default',
                    )


if __name__ == '__main__':
    unittest.main()
