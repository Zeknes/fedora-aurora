#!/usr/bin/env python3
"""Track Aurora's Chromium rebuild deadline for every Fedora Chromium security update.

The Aurora repository has priority over Fedora's, so Aurora systems get a
Fedora Chromium security fix only once Aurora's rebuild is served. For each
Fedora release this script reads Fedora's Chromium security updates from Bodhi
and the chromium and chromium-common packages that each Aurora channel serves,
and keeps one GitHub issue per Fedora update while Aurora is behind it
(docs/chromium/security-updates.md):

- the clock starts when Fedora first pushes the update (updates-testing or
  updates); Aurora's testing channel is due 72 hours later and stable 7 days
  later; urgent/high updates escalate at 48 hours;
- Aurora is current only when its chromium, with the Aurora release suffix
  removed, is at least Fedora's version-release and chromium-common is the
  same build. A higher `.auroraN` suffix alone never counts;
- the issue is labelled `chromium-security`, gains `overdue` and a comment when
  a deadline passes, and is closed once every channel is current.

This is security freshness only. Whether a snapshot carries Aurora's Chromium
at all is assemble-repository.py's REQUIRED_TOGETHER check.

    check-chromium-security.py [--release 44 --release 45] [--live]

Without --live it prints what it would do. It exits 1 while an obligation is
overdue. --bodhi and --served read saved responses instead of the network.
"""
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import browser_security_sla as sla  # noqa: E402

POLICY = sla.Policy(
    display_name='Chromium',
    package='chromium',
    companion='chromium-common',
    label='chromium-security',
    label_description='Aurora Chromium rebuild owed for a Fedora security update',
    marker_prefix='chromium-security-sla',
    doc='docs/chromium/security-updates.md',
    workflow='.github/workflows/track-chromium.yml',
    mention_env='CHROMIUM_SLA_MENTION',
)

BODHI = sla.BODHI
SITE = sla.SITE
DOC = POLICY.doc
CHANNELS = sla.CHANNELS
DUE = sla.DUE
ESCALATE = sla.ESCALATE
ESCALATING_SEVERITY = sla.ESCALATING_SEVERITY
PACKAGES = POLICY.packages
WITHDRAWN = sla.WITHDRAWN
LABEL = POLICY.label
OVERDUE = sla.OVERDUE
LABELS = POLICY.labels
OWNERS = sla.OWNERS

Update = sla.make_update_class(POLICY.package)
Issue = sla.Issue
GitHub = sla.make_github_class(POLICY)
utc = sla.utc
stamp = sla.stamp
base_evr = sla.base_evr


def marker(alias):
    return sla.marker(POLICY, alias)


def comment_marker(alias, event):
    return sla.comment_marker(POLICY, alias, event)


def parse_update(data):
    return sla.parse_update(POLICY, Update, data)


def served_packages(primary):
    return sla.served_packages(POLICY, primary)


def freshness(served_map, update):
    return sla.freshness(POLICY, served_map, update)


def alias_of(issue):
    return sla.alias_of(POLICY, issue)


def title(update):
    return sla.title(POLICY, update)


def body(update, status, mention, repository):
    return sla.body(POLICY, update, status, mention, repository)


def plan(update, status, issue, now, mention='', repository='aurora-silicon/fedora-aurora'):
    return sla.plan(POLICY, update, status, issue, now, mention, repository)


def plan_withdrawn(update, issue):
    return sla.plan_withdrawn(POLICY, update, issue)


def bodhi_updates(fedora, saved=None):
    return sla.bodhi_updates(POLICY, Update, fedora, saved)


def bodhi_update(alias):
    return sla.bodhi_update(POLICY, Update, alias)


def served(fedora, channel, saved=None):
    return sla.served(POLICY, fedora, channel, saved)


def main():
    return sla.run_main(POLICY, __doc__, GitHub, bodhi_updates, bodhi_update, served)


if __name__ == '__main__':
    sys.exit(main())
