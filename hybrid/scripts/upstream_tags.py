"""Compare numeric upstream tags with the stable Windows x64 catalog entry."""
import re
import subprocess

UPSTREAM = 'https://github.com/redhat-developer/vscode-java'


def version_key(version):
    return tuple(map(int, version.split('.')))


def fetch_tags():
    return subprocess.check_output(
        ['git', 'ls-remote', '--refs', '--tags', UPSTREAM + '.git', 'refs/tags/v*'],
        text=True, timeout=90
    )


def compare_tags(refs, current, catalog):
    tags = {}
    for line in refs.splitlines():
        match = re.fullmatch(r'([0-9a-f]{40})\s+refs/tags/v([0-9]+\.[0-9]+\.[0-9]+)', line)
        if match:
            tags[match[2]] = match[1]
    if current not in tags:
        raise ValueError('Missing pinned upstream tag v' + current)
    versions = sorted(tags, key=version_key, reverse=True)
    latest = versions[0]
    if version_key(latest) > version_key(catalog):
        status = 'waiting-for-vsix'
    elif version_key(latest) < version_key(catalog):
        status = 'waiting-for-tag'
    elif latest != current:
        status = 'ready'
    else:
        status = 'current'
    return dict(latestTag='v' + latest, tagObject=tags[latest], status=status,
                newTags=['v' + v for v in versions if version_key(v) > version_key(current)],
                needsAdaptation=status == 'ready',
                compare=f'{UPSTREAM}/compare/v{current}...v{latest}')
