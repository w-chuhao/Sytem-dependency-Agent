"""Export an explicitly selected skill as a minimal OpenCode ZIP."""

import argparse
from pathlib import Path
import re
import zipfile


SKIP_DIRS = {'agents', '__pycache__', '.pytest_cache', '.git', 'node_modules', '.venv'}


def package(skill, archive, readme=None):
    """Adapt the manifest and preserve selected skill files without transfer extras."""
    skill = skill.resolve()
    text = (skill / 'SKILL.md').read_text(encoding='utf-8-sig')
    parts = text.split('---', 2)
    if len(parts) != 3 or parts[0].strip():
        raise ValueError('SKILL.md must start with YAML frontmatter.')
    front, body = parts[1], parts[2]
    match = re.search(r'^name:\s*([a-z0-9]+(?:-[a-z0-9]+)*)\s*$', front, re.MULTILINE)
    if not match or not re.search(r'^description:\s*\S', front, re.MULTILINE):
        raise ValueError('Expected name and description in skill frontmatter.')
    name = match.group(1)
    if name != skill.name or len(name) > 64:
        raise ValueError('Skill name must match its directory and be at most 64 characters.')
    # Convert explicit Codex dollar mentions; leave domain workflow rules intact.
    front = front.replace('$' + name, 'the ' + name + ' skill')
    body = body.replace('`$' + name + '`', 'the ' + name + ' skill')
    body = body.replace('$' + name, 'the ' + name + ' skill')
    if re.search(r'^compatibility:', front, re.MULTILINE):
        front = re.sub(r'^compatibility:.*$', 'compatibility: opencode', front, flags=re.MULTILINE)
    else:
        front = front.rstrip() + '\ncompatibility: opencode\n'
    prefix = '.opencode/skills/' + name + '/'
    payload = {}
    for path in sorted(skill.rglob('*')):
        relative = path.relative_to(skill)
        if not path.is_file() or any(part in SKIP_DIRS for part in relative.parts):
            continue
        if path.suffix in {'.pyc', '.pyo'}:
            continue
        if path.name.startswith('.env'):
            raise ValueError('Private environment files cannot be exported.')
        if path.suffix == '.json':
            raise ValueError('Document required JSON transport renaming before exporting.')
        payload[prefix + relative.as_posix()] = path.read_bytes()
    payload[prefix + 'SKILL.md'] = ('---\n' + front.strip() + '\n---' + body).encode('utf-8')
    for ref in re.findall(r'references/[A-Za-z0-9_./-]+\.md', body):
        if prefix + ref not in payload:
            raise ValueError('Missing skill reference: ' + ref)
    if readme is not None:
        payload['README.md'] = readme.read_bytes()
    archive = archive.resolve()
    if archive.is_relative_to(skill):
        raise ValueError('Write the ZIP outside the selected skill directory.')
    archive.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED) as bundle:
        for entry, data in sorted(payload.items()):
            bundle.writestr(entry, data)
    with zipfile.ZipFile(archive) as bundle:
        assert bundle.testzip() is None
        assert set(bundle.namelist()) == set(payload)
        for entry, data in payload.items():
            assert bundle.read(entry) == data, entry
    print(f'Verified {len(payload)} files for {name}: {archive}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skill', type=Path, required=True, help='Directory of the requested skill')
    parser.add_argument('--output', type=Path, required=True, help='Local destination ZIP')
    parser.add_argument('--readme', type=Path, help='Optional command/setup instructions')
    args = parser.parse_args()
    package(args.skill, args.output, args.readme)
