"""Package the English fork history followed by the original Red Hat notes."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
HEADING = re.compile(r'^## (\d+\.\d+\.\d+-r\d+) \(([A-Z][a-z]+ \d{1,2}, \d{4})\)$', re.M)


def packaged_markdown(text):
    # Local repository links would resolve against the upstream repository.
    return re.sub(r'\[([^\]]+)\]\((?:[^()/]+\.md|(?:patches|probe)/[^()]+)\)', r'\1', text)


def render(current, upstream, root=ROOT):
    text = (root / 'CHANGELOG-JAVA7.md').read_text('utf8').strip()
    entries = HEADING.findall(text)
    names = [name for name, title in entries if title.strip()]
    if not names or names[0] != current or len(set(names)) != len(entries):
        raise ValueError('Missing, duplicate or misplaced release heading')
    sections = re.split(r'^## ', text, flags=re.M)
    if len(sections) != len(entries) + 1 or not text.startswith('# Change Log\n'):
        raise ValueError('Invalid changelog structure')
    for section in sections[1:]:
        if not re.search(r'^ \* (enhancement|bug fix|build|performance|documentation) - \S', section, re.M):
            raise ValueError('Missing categorized release notes')
    return ('# Java Hybrid — Change Log' + packaged_markdown(text).removeprefix('# Change Log')
            + '\n\n---\n\n# Red Hat — Language Support for Java\n\n').encode('utf8') + upstream
