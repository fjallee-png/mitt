"""Repository hygiene: every committed image is used by a document, and every image a document names exists."""
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _tracked(*patterns):
    out = subprocess.run(['git', 'ls-files', *patterns], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return [l for l in out.splitlines() if l]


def _docs_text():
    return '\n'.join(open(os.path.join(ROOT, f), encoding='utf-8').read() for f in _tracked('*.md'))


def test_every_image_is_referenced():
    text = _docs_text()
    unused = [f for f in _tracked('*.png', '*.jpg', '*.jpeg', '*.gif') if os.path.basename(f) not in text]
    assert not unused, 'images no document names (link them or remove them): %s' % unused


def test_every_named_image_exists():
    names = {os.path.basename(f) for f in _tracked('*.png', '*.jpg', '*.jpeg', '*.gif')}
    text = re.sub(r'```.*?```', '', _docs_text(), flags=re.S)
    text = re.sub(r'--png\s+\S+', '', text)                       # output names in example commands
    named = set(re.findall(r'[\w\-]+\.(?:png|jpe?g|gif)\b', text))
    missing = sorted(n for n in named if n not in names)
    assert not missing, 'documents name images that are not in the repository: %s' % missing
