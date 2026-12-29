%global commit 132d238d6835064e15c4959862ef4273ea43552a
Name: aurora-neo-platform-config
Version: 0.1.0
Release: 9%{?dist}
Summary: MacBook Neo network configuration and choice of the Wi-Fi driver
License: MIT
URL: https://github.com/aurora-silicon/aurora-neo-platform-config
Source0: aurora-neo-platform-config-%{commit}.tar.gz
BuildArch: noarch
BuildRequires: make
BuildRequires: python3
BuildRequires: systemd-rpm-macros

%description
MacBook Neo network configuration. Built from the recorded Aurora source revision.

%prep
%autosetup -n aurora-neo-platform-config-%{commit}

%build

%install
%make_install PREFIX=%{_prefix}
# The pinned source still installs the old palm override.
rm -f %{buildroot}%{_datadir}/libinput/60-aurora-neo-j700.quirks

%check
sh tests/run.sh

# No %%systemd_post: only "aurora-wifi-driver softmac" enables this service.
%preun
%systemd_preun aurora-wifi-driver.service

%files
%license LICENSE
%doc README.md
%{_prefix}/lib/NetworkManager/conf.d/80-aurora-neo-mt7932.conf
%{_bindir}/aurora-wifi-driver
%{_unitdir}/aurora-wifi-driver.service

%changelog
* Tue Dec 29 2026 Ryan Murray <ryan@aurorasilicon.org> - 0.1.0-9
- Add aurora-wifi-driver, which switches to the experimental mt7932-softmac
  driver from the next restart on, and back. It stays off until somebody asks.

* Tue Dec 15 2026 Ryan Murray <ryan@aurorasilicon.org> - 0.1.0-8
- Refresh aurora-neo-platform-config pin to aurora-silicon/aurora-neo-platform-config 0d06d3a87b (shared Apple trackpad palm policy).

* Mon Dec 14 2026 Erik Bourget <erik@ebourget.net> - 0.1.0-7
- Retire the board-specific libinput palm override.

* Sun Dec 13 2026 Ryan Murray <ryan@aurorasilicon.org> - 0.1.0-6
- Refresh aurora-neo-platform-config pin to aurora-silicon/aurora-neo-platform-config 1b727a4769.

* Tue Dec 01 2026 Ryan Murray <ryan@aurorasilicon.org> - 0.1.0-5
- Track aurora-neo-platform-config main at 6d816cf5 (release 5 clears installed 0.1.0-4).

* Fri Oct 30 2026 Ryan Murray <ryan@aurorasilicon.org> - 0.1.0-2
- Track main at 8f18039: the J700 trackpad libinput quirk. The kernel
  reports palms as MT_TOOL_PALM, so size-based palm detection is turned off
  for this trackpad and flat thumbs are no longer rejected.
* Sun Oct 18 2026 Aurora Silicon <hey@djdev.me> - 1
- Initial Fedora Aurora package.
