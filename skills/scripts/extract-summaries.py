#!/usr/bin/env python3
"""Generate INDEX.md using the same frontmatter rules as extract-summaries.ps1.

Standard library only. Keep both generators' output in sync; CI checks each.
"""
import argparse
from pathlib import Path
import re
import subprocess


SKIP_DIRS = {'ops', 'scripts', 'config', 'tests', 'field-journal', 'references'}
NOTICE = '> 本文件由 `skills/scripts/extract-summaries.py` / `extract-summaries.ps1` 自动生成，**请勿手改**。'


def skill_files(root):
    skills = root / 'skills'
    try:
        result = subprocess.run(
            ['git', '-C', str(root), 'ls-files', '-z', '--', 'skills/**/SKILL.md'],
            capture_output=True, check=True,
        )
        candidates = [root / p for p in result.stdout.decode('utf-8').split('\0') if p]
        candidates = [p for p in candidates if p.is_file()]
    except (OSError, subprocess.CalledProcessError):
        candidates = []
    if not candidates:
        candidates = list(skills.rglob('SKILL.md'))
    return sorted(
        (p for p in candidates
         if p != skills / 'SKILL.md' and p.relative_to(skills).parts[0] not in SKIP_DIRS),
        key=lambda p: p.relative_to(skills).as_posix().casefold(),
    )


def summary(path, skills):
    relative = path.relative_to(skills)
    name = description = ''
    in_frontmatter = block_mode = False
    # Match the existing generator's deliberately small frontmatter subset.
    for line in path.read_text(encoding='utf-8-sig').splitlines()[:15]:
        if line.startswith('---'):
            if in_frontmatter:
                break
            in_frontmatter = True
            continue
        if not in_frontmatter:
            continue
        match = re.match(r'^name:\s*(.+)$', line, re.I)
        if match:
            name = match[1].strip()
            continue
        if re.match(r'^description:\s*\|', line, re.I):
            block_mode = True
            continue
        match = re.match(r'^description:\s*(.+)$', line, re.I)
        if match:
            description = match[1].strip()
            continue
        if block_mode:
            match = re.match(r'^\s{2,}(.+)$', line)
            if match and not description:
                description = match[1].strip()
            elif re.match(r'^\S', line):
                block_mode = False
    name = name or relative.parts[0]
    description = description or '(无摘要)'
    # PowerShell String.Length/Substring count UTF-16 code units.
    encoded = description.encode('utf-16-le')
    if len(encoded) > 320:
        description = encoded[:314].decode('utf-16-le', errors='replace') + '...'
    return name, description.replace('|', r'\|'), relative.as_posix()


def generate(root):
    rows = [summary(p, root / 'skills') for p in skill_files(root)]
    lines = [
        '# reverse-skill 技能导航索引', '', NOTICE,
        '> 修改摘要请编辑对应模块 `SKILL.md` 的 frontmatter `description`，然后重跑脚本。',
        '', '## 模块总览', '', '| 模块 | 摘要 |', '|------|------|',
    ]
    lines.extend(f'| [{name}]({path}) | {desc} |' for name, desc, path in rows)
    lines.extend(['', '## 目录树', '', '```'])
    lines.extend(f'skills/{Path(path).parent.as_posix()}/' for _, _, path in rows)
    lines.extend([
        '```', '', '## 路由', '',
        'PRIMARY 路由由 `skills/config/routing.json`（唯一事实源）驱动；平台原生入口：`master-route.ps1`（Windows）/ `master-route.sh`（Linux、macOS、Kali）。',
        '歧义场景读 `skills/routing.md` 全矩阵；CTF 多类型任务走 `CTF-Sandbox-Orchestrator/`。',
    ])
    return '\n'.join(lines) + '\n', len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='check without writing')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    index = root / 'skills/INDEX.md'
    content, count = generate(root)
    if args.check:
        matches = index.is_file() and index.read_text(encoding='utf-8-sig') == content
        print('[CHECK] INDEX.md ' + ('up to date' if matches else 'out of date (run extract-summaries.py)'))
        return 0 if matches else 1
    index.write_bytes(content.encode('utf-8-sig'))
    print(f'INDEX.md regenerated: {count} modules')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
