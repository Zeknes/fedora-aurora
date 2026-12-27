# SPDX-License-Identifier: MIT
"""The generic image initramfs leaves the PCIe eGPU DRM drivers and their firmware out."""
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


def omitted(*bound, hostonly='yes', override='', confdir='', sysroot='', existing=''):
    with tempfile.TemporaryDirectory() as tmp:
        pci = Path(tmp) / 'pci'
        for card, driver in enumerate(bound):
            (pci / driver / f'0000:0{card}:00.0/drm/card{card}').mkdir(parents=True)
        conf = CONF.read_text().replace('/sys/bus/pci/drivers/', f'"{pci}"/')
        result = subprocess.run(
            ['bash', '-euc', conf + '\nprintf "%s" "$omit_drivers"'],
            env=dict(hostonly=hostonly, hostonly_l=override, add_confdir=confdir,
                     dracutsysrootdir=sysroot, omit_drivers=existing),
            text=True, capture_output=True, check=True)
        return set(result.stdout.split())


class InitrdEgpuOmit(unittest.TestCase):
    def test_hostonly_permits_the_bound_driver_for_the_display(self):
        for driver in ('amdgpu', 'radeon', 'nouveau'):
            with self.subTest(driver=driver):
                self.assertEqual(omitted(driver), omitted() - {driver})
        self.assertEqual(omitted('amdgpu', 'nouveau'), {'radeon', 'xe'})
        self.assertEqual(omitted('radeon', hostonly='no', override='yes'),
                         omitted() - {'radeon'})

    def test_generic_images_ignore_the_build_hosts_gpu(self):
        self.assertEqual(omitted('amdgpu', override='no'), omitted())
        self.assertEqual(omitted('amdgpu', hostonly='no'), omitted())
        self.assertEqual(omitted('amdgpu', sysroot='/image'), omitted())
        self.assertEqual(omitted('amdgpu', confdir='/usr/lib/kdump/dracut.conf.d'), omitted())

    def test_no_new_drivers_or_override_of_local_omissions(self):
        self.assertEqual(omitted('xe', 'nvidia', 'appledrm'), omitted())
        self.assertEqual(omitted('amdgpu', existing=' amdgpu test_driver '),
                         omitted() | {'test_driver'})

    def test_every_pcie_gpu_driver_the_kernel_builds_is_omitted(self):
        config = CONFIG.read_text()
        built = {module for symbol, module in PCIE_GPU_DRIVERS.items()
                 if re.search(rf'^CONFIG_{symbol}=[ym]$', config, re.M)}
        self.assertTrue(built, 'the kernel builds no PCIe GPU driver; update this test')
        self.assertLessEqual(built, omitted())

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
