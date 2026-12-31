# SPDX-License-Identifier: MIT
"""Generic initrds omit PCIe eGPU DRM drivers; host-only initrds permit bound ones."""
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / 'packages/aurora-platform'
CONF = PACKAGE / '90-aurora-egpu-initrd.conf'
SPEC = PACKAGE / 'aurora-platform.spec'
CONFIG = ROOT / 'packages/kernel-aurora/required-config'

# Kconfig symbol -> module of a PCIe GPU driver (an eGPU on Apple Silicon).
PCIE_GPU_DRIVERS = {
    'DRM_AMDGPU': 'amdgpu',
    'DRM_RADEON': 'radeon',
    'DRM_NOUVEAU': 'nouveau',
    'DRM_NOVA': 'nova_drm',
    'DRM_XE': 'xe',
    'DRM_I915': 'i915',
    'DRM_AST': 'ast',
}

ALL_OMITTED = {'amdgpu', 'radeon', 'nouveau', 'xe'}


def run_conf(*bound, hostonly='yes', override='', confdir='', sysroot='', existing='',
             setup_pci=None, extra_script='', nullglob=False):
    with tempfile.TemporaryDirectory() as tmp:
        pci = Path(tmp) / 'pci'
        for card, driver in enumerate(bound):
            (pci / driver / f'0000:0{card}:00.0/drm/card{card}').mkdir(parents=True)
        if setup_pci is not None:
            setup_pci(Path(tmp), pci)
        conf = CONF.read_text().replace('/sys/bus/pci/drivers/', f'"{pci}"/')
        prefix = 'shopt -s nullglob\n' if nullglob else ''
        env = dict(hostonly=hostonly, hostonly_l=override, add_confdir=confdir,
                   dracutsysrootdir=sysroot, omit_drivers=existing)
        result = subprocess.run(
            ['bash', '-euc', prefix + conf + '\n' + extra_script + 'printf "%s" "$omit_drivers"'],
            env=env, text=True, capture_output=True, check=True)
        return set(result.stdout.split())


def omitted(*bound, **kwargs):
    return run_conf(*bound, **kwargs)


class InitrdEgpuOmit(unittest.TestCase):
    def test_hostonly_permits_the_bound_driver_for_the_display(self):
        for driver in ('amdgpu', 'radeon', 'nouveau', 'xe'):
            with self.subTest(driver=driver):
                self.assertEqual(omitted(driver), ALL_OMITTED - {driver})
        self.assertEqual(omitted('amdgpu', 'nouveau'), {'radeon', 'xe'})
        self.assertEqual(omitted('radeon', hostonly='no', override='yes'),
                         ALL_OMITTED - {'radeon'})

    def test_hostonly_works_with_symlinked_sysfs_pci_device_and_nullglob(self):
        def make_sysfs_symlink(root, pci):
            dev = root / 'devices/pci0000:00/0000:05:00.0'
            (dev / 'drm/card1').mkdir(parents=True)
            (dev / 'drm/renderD128').mkdir(parents=True)
            (pci / 'amdgpu').mkdir(parents=True)
            (pci / 'amdgpu/0000:05:00.0').symlink_to(dev)

        for nullglob in (False, True):
            with self.subTest(nullglob=nullglob):
                self.assertEqual(
                    omitted(setup_pci=make_sysfs_symlink, nullglob=nullglob),
                    ALL_OMITTED - {'amdgpu'},
                )

    def test_generic_and_special_images_ignore_the_build_hosts_gpu(self):
        self.assertEqual(omitted('amdgpu', override='no'), ALL_OMITTED)
        self.assertEqual(omitted('amdgpu', hostonly='no'), ALL_OMITTED)
        self.assertEqual(omitted('amdgpu', hostonly='', override=''), ALL_OMITTED)
        self.assertEqual(omitted('amdgpu', sysroot='/image'), ALL_OMITTED)
        self.assertEqual(omitted('amdgpu', confdir='/usr/lib/kdump/dracut.conf.d'), ALL_OMITTED)

    def test_non_drm_or_unbound_devices_and_local_omissions_stay_omitted(self):
        def make_non_display_bindings(root, pci):
            # Bound PCI device with no drm/card* (e.g., probe failed or render-only node)
            (pci / 'amdgpu/0000:05:00.0/drm/renderD128').mkdir(parents=True)
            # Broken symlink under radeon
            (pci / 'radeon').mkdir(parents=True)
            (pci / 'radeon/0000:06:00.0').symlink_to(root / 'missing')
            # Regular file instead of directory for card0
            (pci / 'nouveau/0000:07:00.0/drm').mkdir(parents=True)
            (pci / 'nouveau/0000:07:00.0/drm/card0').write_text('')
            # Device bound to vfio-pci
            (pci / 'vfio-pci/0000:08:00.0').mkdir(parents=True)

        self.assertEqual(omitted(setup_pci=make_non_display_bindings), ALL_OMITTED)
        self.assertEqual(omitted('nvidia', 'appledrm'), ALL_OMITTED)
        self.assertEqual(omitted('amdgpu', existing=' amdgpu test_driver '),
                         ALL_OMITTED | {'test_driver'})

    def test_conf_passes_dracut_whitespace_check_and_leaves_no_helpers(self):
        # Match dracut's check_conf_file() pattern: values in += must have surrounding spaces.
        for lineno, line in enumerate(CONF.read_text().splitlines(), 1):
            self.assertNotRegex(
                line,
                r'^[^#]*\+=("[^ ]|.*[^ ]")',
                f'line {lineno} triggers dracut check_conf_file warning: {line}',
            )
        # Ensure helper function and loop variable are cleaned up after sourcing.
        check_clean = (
            'if declare -p aurora_driver >/dev/null 2>&1; then exit 11; fi\n'
            'if declare -F aurora_egpu_present >/dev/null 2>&1; then exit 12; fi\n'
        )
        self.assertEqual(run_conf('amdgpu', extra_script=check_clean), ALL_OMITTED - {'amdgpu'})

    def test_every_pcie_gpu_driver_the_kernel_builds_is_omitted(self):
        config = CONFIG.read_text()
        built = {module for symbol, module in PCIE_GPU_DRIVERS.items()
                 if re.search(rf'^CONFIG_{symbol}=[ym]$', config, re.M)}
        self.assertTrue(built, 'the kernel builds no PCIe GPU driver; update this test')
        self.assertLessEqual(built, omitted())
        self.assertLessEqual(built, omitted('amdgpu', 'radeon', 'nouveau', 'xe', override='no'))

    def test_no_apple_display_driver_is_omitted(self):
        early = (PACKAGE / 'early-kms-module-setup.sh').read_text()
        for module in omitted():
            self.assertNotRegex(early, rf'\b{module}\b')
        self.assertFalse({'appledrm', 'apple_drm', 'adpdrm', 'simpledrm'} & omitted())

    def test_the_package_installs_it_for_dracut(self):
        spec = SPEC.read_text()
        source = re.search(r'^(Source\d+):\s*90-aurora-egpu-initrd\.conf$', spec, re.M)
        self.assertIsNotNone(source)
        number = source.group(1)[len('Source'):]
        self.assertIn(f'install -Dpm0644 %{{SOURCE{number}}} %{{buildroot}}%{{_prefix}}/lib/dracut/dracut.conf.d/90-aurora-egpu-initrd.conf', spec)
        self.assertRegex(spec, r'(?m)^%\{_prefix\}/lib/dracut/dracut\.conf\.d/90-aurora-egpu-initrd\.conf$')


if __name__ == '__main__':
    unittest.main()
