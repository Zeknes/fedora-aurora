%global commit 379f1c9d986d6a56db725398a626713f73328409
Name: aurora-diag
Version: 0.6.0
Release: 7%{?dist}
Summary: Hardware diagnostics and support reports for Apple silicon Macs
License: MIT
URL: https://github.com/aurora-silicon/aurora-diag
Source0: aurora-diag-%{commit}.tar.gz
BuildArch: noarch
BuildRequires: make python3
Requires: python3
Suggests: python3-textual
Suggests: alsa-utils
Suggests: vulkan-tools
Suggests: wayland-utils
Suggests: mesa-demos
Suggests: iw
Suggests: smartmontools
Suggests: bluez
Suggests: glib2
Suggests: python3-gobject
Suggests: gtk4
Suggests: gstreamer1-plugins-base
Suggests: gstreamer1-plugins-good
Suggests: gstreamer1-plugin-gtk4
Suggests: pipewire-gstreamer

%description
Shows every sensor, clock, hardware block, service and GPU API (Vulkan,
OpenGL, GLES) on Apple silicon Macs, says what works and what does not,
changes what may be changed with a journal and automatic restore, and
gives a fast pass/warn/fail check plus snapshots and diffs to confirm a
new kernel did not regress. aurora-help writes a redacted support report
to attach to a question or bug report, and aurora-panic-log shows the
last panic iBoot kept for the next OS.

%prep
%autosetup -n aurora-diag-%{commit}

%build

%check
make check

%install
make install DESTDIR=%{buildroot} PREFIX=%{_prefix}

%files
%license LICENSE
%doc %{_docdir}/aurora-diag
%{_bindir}/aurora-diag
%{_bindir}/aurora-help
%{_bindir}/aurora-panic-log
%{_datadir}/aurora-diag
%{_datadir}/applications/org.aurorasilicon.Diag.desktop

%changelog
* Wed Dec 30 2026 Ryan Murray <ryan@aurorasilicon.org> - 0.6.0-7
- Refresh to aurora-diag 379f1c9d986d: add aurora-help one-command redacted
  support report (aurora-diag#124) plus firewall log filtering and fan/thermal
  fixes.
- Switch optional GUI/dashboard helpers from Recommends to Suggests so default
  installation via aurora-platform-core stays lightweight.

* Mon Dec 21 2026 Ryan Murray <ryan@aurorasilicon.org> - 0.6.0-6
- Report HDR capabilities and check directly enabled display managers.
- Recommend wayland-utils for the optional compositor probe.

* Sat Dec 19 2026 DjDeveloperr <43033058+DjDeveloperr@users.noreply.github.com> - 0.6.0-5
- Check drm_aurora telemetry and GPU readiness. Report passive speaker coverage as partial.

* Tue Dec 15 2026 Ryan Murray <ryan@aurorasilicon.org> - 0.6.0-4
- Refresh aurora-diag pin to aurora-silicon/aurora-diag 865530f74b (audio/clocks/display/GPU/KMS hardening and djcheck JSON fallback).

* Sun Dec 13 2026 Ryan Murray <ryan@aurorasilicon.org> - 0.6.0-3
- Track aurora-silicon/aurora-diag main at 36b412e55329 (#47-#54).

* Sun Dec 13 2026 Ryan Murray <ryan@aurorasilicon.org> - 0.6.0-2
- Refresh aurora-diag pin to aurora-silicon/aurora-diag 7a72449527.

* Tue Dec 08 2026 Ryan Murray <ryan@aurorasilicon.org> - 0.6.0-1
- Refresh to aurora-diag 8ea41548: privacy-demo (camera, main and low-power
  microphone switches to see the privacy indicator; headless mode for tests).

* Sat Nov 28 2026 Ryan Murray <ryan@aurorasilicon.org> - 0.5.0-3
- Refresh to aurora-diag 9a389236 (show panel backlight off when eDP is disconnected).

* Wed Nov 25 2026 Ryan Murray <ryan@aurorasilicon.org> - 0.5.0-2
- Refresh to aurora-diag 32f232c6 (interrupt diagnostics and fixes).

* Thu Nov 12 2026 Aurora Silicon <ryan@aurorasilicon.org> - 0.5.0-1
- Initial package: aurora-diag 0.5.0 and aurora-panic-log, opt-in.
- aurora-diag status: kernel, fleet tag, boot chain and firmware versions,
  each block reported vs working, GPU APIs and services.
- report removes personal data (host and user names, MAC/IP, serial, Wi-Fi
  names, UUIDs), names files after the board and writes them mode 0600.
- speakerguardd v2 in the audio category.
