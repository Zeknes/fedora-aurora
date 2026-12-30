# Chromium security updates

Aurora's Chromium is Fedora's package built with VA-API enabled on `aarch64`
for Apple AVD ([README](README.md)). The Aurora repository has `priority=1`, so
dnf takes Chromium only from Aurora and never offers Fedora's build, even when
Fedora's is newer. A Fedora Chromium security fix therefore reaches Aurora
systems only once Aurora's rebuild is served. This document sets the deadline
for that rebuild and what happens when it is missed.

## Trigger

A Fedora Chromium update of type `security` for Fedora 44 or Fedora 45, as
recorded in [Bodhi](https://bodhi.fedoraproject.org/updates/?packages=chromium&type=security).
The clock starts when Fedora first pushes it, to `updates-testing` or straight
to `updates`, whichever comes first. An update Fedora unpushes or revokes ends
the obligation. Bugfix and enhancement updates have no deadline; the tracker
still rebuilds them.

## Deadlines

| Aurora channel | Due after Fedora's push |
|---|---|
| testing (Fedora 44 and 45) | 72 hours |
| stable (Fedora 44 and 45, once served) | 7 days |
| edge (Fedora 44 and 45, once served) | 7 days |

The deadline covers `chromium` and the matching `chromium-common`, built from
the same source package. Each Fedora release has its own Bodhi update and its
own deadline.

Severity is Bodhi's. `urgent` (critical) and `high` updates keep the same
deadlines but escalate at 48 hours if testing is still behind. Others escalate
when a deadline passes.

## Owners

- Accountable: the distro merge-train maintainers.
- Backup: the release coordinator, who takes over when the maintainers have
  not acted by the escalation point.

The repository variable `CHROMIUM_SLA_MENTION` (a team or user handle) is
mentioned in escalation and overdue comments.

## Meeting the deadline

A rebuild is "served" only after every step below is done for both Fedora
releases:

1. **Import.** `track-chromium.yml` imports Fedora's f44/f45 dist-git heads
   every two hours with `scripts/import-fedora-chromium.py`. Fedora's files are
   kept byte for byte; the lookaside archives are fetched by their SHA-512
   from `sources`.
2. **Build and test.** The proposal branch `auto/chromium-<version>-<f44>-<f45>`
   builds Chromium and `chromium-common` for both releases (`rpms.yml`) and
   runs the source checks (`checks.yml`, including `tests/test_chromium.py`).
3. **Publish.** A passing proposal is merged and `publish.yml` signs the
   packages and the repository index and deploys the testing channel.
   Promoting to stable is `promote.yml`.
4. **Verify.** The deadline is met only when the served channel's metadata
   says so (see Freshness), not when a build or merge succeeds.

If the proposal build fails, fix it on the proposal branch or on main before
the escalation point. If it cannot be fixed in time, publish the fallback
below in the tracking issue and in the release notes before the deadline,
and keep working on the rebuild.

## Freshness

`scripts/check-chromium-security.py`, run by the `security-sla` job in
`track-chromium.yml` every two hours, checks each Fedora release:

- it reads Fedora's Chromium security updates from Bodhi, both `testing` and
  `stable` (and `obsolete` ones that were pushed);
- it reads `chromium` and `chromium-common` from the primary metadata each
  Aurora channel serves (`https://aurorasilicon.org/fedora-aurora/<release>/<channel>/aarch64`);
- a channel is current for an update when its `chromium`, with the Aurora
  release suffix (`.auroraN`) removed, is at least Fedora's version-release,
  and `chromium-common` is the same build. Comparing Fedora's full release,
  not only the upstream version, catches Fedora security rebuilds that add
  patches to the same upstream version. A higher `.auroraN` suffix alone
  never makes Aurora current;
- a channel the site does not serve yet (stable before its first promotion)
  is reported as such and not held to a deadline;
- a Fedora release where no Aurora channel serves `chromium` yet is skipped
  until Aurora first publishes it (users continue to receive Fedora's stock
  Chromium until then).

While Aurora is behind an update it keeps one GitHub issue for it, labelled
`chromium-security`, titled with the Fedora build and the testing deadline,
with both due times and each channel's state in its body. It comments once
when an urgent/high update reaches 48 hours, labels the issue `overdue` and
comments once per channel whose deadline has passed, and fails the workflow
run while anything is overdue. It closes the issue once every channel is
current, reopens it if a channel falls behind again, and closes it when
Fedora withdraws the update. Re-running it changes nothing. Set the
repository variable `CHROMIUM_SECURITY_SLA=false` to stop it changing issues.

To check by hand (prints the plan, changes nothing):

```sh
python3 scripts/check-chromium-security.py
```

This is separate from `REQUIRED_TOGETHER` in `scripts/assemble-repository.py`,
which refuses a snapshot that lacks both `chromium.aarch64` and
`chromium-common.aarch64` from Aurora's build.

## Fallback: Fedora's stock Chromium or upstream VA-API builds

When Aurora's rebuild will miss its deadline, users can switch to Fedora's
updated Chromium by hand. Hardware VA-API decoding on AVD falls back to
software decoding until Aurora's rebuild ships; profiles are unchanged.

```sh
# Ignore Aurora's Chromium and Fedora fork excludes, then take Fedora's.
sudo dnf config-manager setopt aurora.excludepkgs=chromium,chromium-common,chromedriver,chromium-headless,chromium-qt5-ui,chromium-qt6-ui
sudo dnf distro-sync --refresh --setopt=disable_excludes='fedora,updates*' \
  chromium chromium-common
```

If you also have any optional Chromium subpackages installed (`chromedriver`,
`chromium-headless`, `chromium-qt5-ui`, `chromium-qt6-ui`), include them in the
`distro-sync` command as well so their versions stay aligned with `chromium`
and `chromium-common`.

Once Aurora serves the rebuild (the tracking issue closes), go back:

```sh
sudo dnf config-manager unsetopt aurora.excludepkgs
sudo dnf distro-sync --refresh chromium chromium-common
```

`dnf config-manager` comes from `dnf5-plugins`. If you already set
`aurora.excludepkgs` for something else, add Chromium to your list rather than
replacing it.

Users who prefer not to wait on an Aurora RPM rebuild can also use official
Google Chrome for Linux arm64 (`.rpm`) or Flathub `org.chromium.Chromium`
(paired with `aurora-flatpak-gl`), both of which already build with VA-API
enabled on `aarch64`.
