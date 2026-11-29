"""Update recognized SuccessLabs logo assets or embeds in a static Pages tree."""
import base64
import hashlib
import re
import sys
from pathlib import Path
from urllib.request import urlopen

OLD = {'2a23dc267886', 'f6c97a1cb40e'}
APPROVED = 'https://raw.githubusercontent.com/nbnayak88/sla-branding/main/assets/logos/sla-logo-aspirational.png'
DATA = re.compile(rb'data:image/(?:png|jpeg|webp);base64,([A-Za-z0-9+/=]{250,})')
TEXT = {'.html', '.htm', '.js', '.jsx', '.tsx', '.vue', '.css', '.liquid', '.svg', '.json'}
IMAGES = {'.png', '.jpeg', '.jpg', '.webp'}
ACADEMY_SRC = re.compile(rb'(<img\b[^>]*?\bsrc\s*=\s*["\'])([^"\']*successlabs-academy-logo\.png)(["\'])', re.I)
APPROVED_SHA256 = 'f48adda1506cabf9c4288d98dcf5ef408286e8f8b25646a498028989e76ed4eb'

def is_legacy(raw):
    return hashlib.sha256(raw).hexdigest()[:12] in OLD

def replace_embed(match):
    try:
        old = base64.b64decode(match[1], validate=True)
    except ValueError:
        return match[0]
    return APPROVED.encode() if is_legacy(old) else match[0]

def use_canonical_if_missing(match, page, root):
    source = match[2].decode()
    if '://' in source or source.startswith('//'):
        return match[0]
    target = root / source.lstrip('/') if source.startswith('/') else page.parent / source
    if target.is_file():
        return match[0]
    return match[1] + APPROVED.encode() + match[3]

def update(root, logo):
    changed = []
    for path in root.rglob('*'):
        if not path.is_file() or path.is_symlink():
            continue
        if any(part in {'.git', 'node_modules', '.github'} for part in path.relative_to(root).parts):
            continue
        ext = path.suffix.lower()
        if ext in IMAGES and 'logo' in path.name.lower() and is_legacy(path.read_bytes()):
            path.write_bytes(logo)
        elif ext in TEXT:
            old = path.read_bytes()
            new = DATA.sub(replace_embed, old)
            if ext in {'.html', '.htm'}:
                new = ACADEMY_SRC.sub(lambda match: use_canonical_if_missing(match,path,root), new)
            if old == new:
                continue
            path.write_bytes(new)
        else:
            continue
        changed.append(path)
    return changed

if __name__ == '__main__':
    root = Path(sys.argv[1])
    if len(sys.argv) == 3:
        logo = Path(sys.argv[2]).read_bytes()
    else:
        with urlopen(APPROVED, timeout=30) as response:
            logo = response.read()
    if hashlib.sha256(logo).hexdigest() != APPROVED_SHA256:
        raise SystemExit('Expected the approved PNG')
    paths = update(root, logo)
    print(f'Updated {len(paths)} approved logo occurrences across files')
