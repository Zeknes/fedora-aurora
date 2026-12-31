# Chromium VA-API over the Apple Video Decoder

Stock Fedora builds `chromium` on `aarch64` with `%global use_vaapi 0` and
`%global use_v4l2_codec 1`, and strips `/etc/chromium/chromium.conf` down to a
comment when `use_vaapi` is off. On Apple Silicon:

- with default flags, Chromium decodes all video in software (0 AVD interrupts);
- forcing Chromium's native `V4L2VideoDecoder` allocates too few CAPTURE
  buffers (`num_codec_reference_frames + 2` without `limits::kMaxVideoFrames`),
  dropping roughly 4 of 5 frames at 60 fps on H.264, leaving AV1 in software,
  and hanging/resetting AVD firmware on HEVC (`S265`).

Building Fedora's Chromium with `%global use_vaapi 1` and
`%global use_v4l2_codec 0` on `aarch64` routes hardware decode and encode
through `libva-v4l2-request-avd` (`VaapiVideoDecoder`), matching Debian arm64,
Arch, NixOS, Flathub `org.chromium.Chromium`, and Google Chrome for Linux arm64.

## Package

`packages/chromium` is Fedora's dist-git recipe for Fedora 44 (`f45/` holds
what differs for Fedora 45), imported by `scripts/import-fedora-chromium.py`.
The import keeps every Fedora file byte for byte and changes only:

- `chromium.spec`:
  - flips `%global use_vaapi 1` and `%global use_v4l2_codec 0` in the
    `%ifarch aarch64` / `%if 0%{?fedora} >= 36` block (which also restores
    `BuildRequires: libva-devel` and installs the full `chromium.conf`);
  - sets `%global enable_debug 0` to omit `-debuginfo` packaging and fit the
    native heavy builder (Fedora's GN args already set `symbol_level=0` and
    `blink_symbol_level=0`);
  - sets `%global useapikey 0` and scrubs Fedora's literal Google API key and
    OAuth client credentials to `%nil`;
  - appends `.aurora1` to Fedora's `Release`, so Aurora's build replaces
    Fedora's stock package;
  - marks the recipe `# aurora-builder: heavy`.
- `chromium.conf`:
  - appends `ChromeOSHWVBREncoding,VaapiIgnoreDriverChecks` to the default
    `GRAPHIC_DRIVER` branch so VA-API stays active under Vulkan/WebGPU on
    Borealis and hardware video encoding is enabled on AVE.

Fedora's lookaside archives (`sources`) are fetched at build time by
`scripts/fetch-fedora-lookaside.py`.

Because `# aurora-builder: heavy` is set, pushes and pull requests never build
Chromium implicitly; a manual `rpms.yml` run with `packages=chromium` and
`releases='44 45'` builds it for both releases in `rpm-heavy` on the 30/32-vCPU
managed arm64 pool (`ubicloud-standard-30-arm` /
`nscloud-ubuntu-24.04-arm64-32x64` when enabled).

## Updates

The Aurora repository has priority over Fedora's, so a Fedora Chromium update
reaches Aurora systems only after it is rebuilt here.
`.github/workflows/track-chromium.yml` runs every two hours: it imports the
current f44/f45 heads, pushes `auto/chromium-<version>-<f44>-<f45>` when they
changed, dispatches its Chromium build and source checks, and on a later run
merges it once both passed and dispatches the `main`-branch `rpms.yml` build
(whose `refs/heads/main` managed-runner provenance lets `publish.yml` publish
the rebuilt RPMs on completion). A failed proposal build fails the workflow.
`TRACK_CHROMIUM=false` stops the tracker and `AUTO_MERGE_CHROMIUM=false` keeps
proposals unmerged.

Fedora security updates have a deadline: Aurora's testing channel must serve
the rebuild within 72 hours of Fedora's push and stable within 7 days. The
owners, escalation, freshness checks, stock Fedora fallback, and zero-build
alternatives are in [security-updates.md](security-updates.md).

To import by hand:

```sh
python3 scripts/import-fedora-chromium.py          # clones f44 and f45
python3 scripts/import-fedora-chromium.py --check  # is packages/chromium current?
```

## Checks

`tests/test_chromium.py` covers the spec and `chromium.conf` edits, lookaside
format, dist-git pins, shell syntax, and `track-chromium.yml` workflow rules.
`tests/test_chromium_security.py` covers the Bodhi security-update SLA tracker.
