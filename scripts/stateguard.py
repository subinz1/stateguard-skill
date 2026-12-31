#!/usr/bin/env python3
"""
StateGuard - Zero-dependency AI UI State & Accessibility Guard
Audits frontend code for missing empty, loading, error, disabled, and accessible states.
"""

import os
import re
import sys
import json
import argparse
import shlex

IGNORED_DIRS = {
    'node_modules', '.git', 'dist', 'build', '.dart_tool',
    '__pycache__', '.next', '.nuxt', '.svelte-kit', 'coverage'
}

SUPPORTED_EXTENSIONS = (
    '.tsx', '.jsx', '.ts', '.js', '.vue', '.svelte', '.html', '.dart'
)

# Rule 1: Inaccessible click handler on non-semantic container
INACCESSIBLE_CLICK_REGEX = re.compile(
    r'<(?:div|span|p|li|section|header|footer)\b[^>]*\bon(?:Click|Tap)\s*=',
    re.IGNORECASE
)

# Rule 2: Array iteration mapping
ARRAY_MAP_REGEX = re.compile(r'\b([A-Za-z0-9_]+)\.map\s*\(')

# Rule 3: Form submit button lacking disabled state
SUBMIT_BUTTON_REGEX = re.compile(
    r'''<button\b(?![^>]*(?<![-\w:])disabled(?:\s*=|\s|/?>))[^>]*\btype\s*=\s*(?:["']submit["']|\{\s*["']submit["']\s*\})''',
    re.IGNORECASE
)

# Rule 4: Arbitrary / Extreme z-index
EXTREME_Z_REGEX = re.compile(r'\bz-(?:\[(9{3,}|[0-9]{4,})\]|(9{3,}|[0-9]{4,}))(?![A-Za-z0-9_-])')

# Rule 5: Image without alt attribute
IMG_WITHOUT_ALT_REGEX = re.compile(r'<img\b(?![^>]*(?<![-\w:])alt\s*=)[^>]*>', re.IGNORECASE)

# Checks if code has an actual empty state check for a mapped collection
def has_empty_check(code_without_comments: str, collection_name: str) -> bool:
    collection_name = rf'(?<![\w$]){re.escape(collection_name)}'
    patterns = [
        rf'{collection_name}\.length\s*===?\s*0',
        rf'{collection_name}\.length\s*>\s*0',
        rf'{collection_name}\.length\s*!==?\s*0',
        rf'!{collection_name}\s*\|\|\s*!{collection_name}\.length',
        rf'{collection_name}\.isEmpty',
        rf'{collection_name}\.isNotEmpty',
        rf'if\s*\(\s*!?{collection_name}(?:\.length)?\s*===?\s*0\s*\)',
        rf'{collection_name}\.length\s*===?\s*0\s*\?',
    ]
    for p in patterns:
        if re.search(p, code_without_comments, re.IGNORECASE):
            return True
    return False

def strip_comments(text: str, preserve_strings: bool = False) -> str:
    result = []
    state = 'code'
    quote = ''
    i = 0
    while i < len(text):
        char = text[i]
        pair = text[i:i + 2]
        if state == 'code':
            if pair in ('//', '/*'):
                state = 'line' if pair == '//' else 'block'
                result.extend('  ')
                i += 2
                continue
            if char in ('"', "'", '`'):
                state, quote = 'string', char
                result.append(char if preserve_strings else ' ')
            else:
                result.append(char)
        elif state == 'string':
            if char == '\\' and i + 1 < len(text):
                result.extend(text[i:i + 2] if preserve_strings else '  ')
                i += 2
                continue
            if char == quote:
                state = 'code'
            result.append(char if preserve_strings else ('\n' if char == '\n' else ' '))
        elif state == 'line':
            if char == '\n':
                state = 'code'
                result.append('\n')
            else:
                result.append(' ')
        elif pair == '*/':
            state = 'code'
            result.extend('  ')
            i += 2
            continue
        else:
            result.append('\n' if char == '\n' else ' ')
        i += 1
    return ''.join(result)


def scan_file(file_path: str):
    violations = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            lines = content.split('\n')
    except (OSError, UnicodeError) as exc:
        raise ValueError(f'Cannot scan {file_path}: {exc}') from exc

    code_clean = strip_comments(content)
    code_lines = code_clean.split('\n')
    without_comments = strip_comments(content, preserve_strings=True).split('\n')

    for idx, line in enumerate(lines, 1):
        clean_line = line.strip()
        scan_line = without_comments[idx - 1]
        code_line = code_lines[idx - 1]
        if clean_line.startswith('#'):
            continue

        # 1. Inaccessible Click Handler
        click_match = next((match for match in INACCESSIBLE_CLICK_REGEX.finditer(scan_line)
                            if code_line[match.start()].strip()), None)
        click_tag = scan_line[click_match.start():] if click_match else ''
        has_keyboard_access = all(re.search(pattern, click_tag, re.IGNORECASE) for pattern in (
            r'\brole\s*=', r'\btabIndex\s*=', r'\bonKey(?:Down|Up|Press)\s*='
        ))
        if click_match and not has_keyboard_access:
            violations.append({
                'file': file_path,
                'line': idx,
                'rule': 'inaccessible_click_handler',
                'severity': 'critical',
                'offender': clean_line,
                'issue': 'Interactive non-semantic element may lack a role, tabIndex, or keyboard handler.',
                'remedy': 'Use semantic `<button onClick=...>` or add `role="button" tabIndex={0}` with onKeyDown handler.',
            })

        # 2. Missing Empty State on .map()
        map_match = ARRAY_MAP_REGEX.search(code_line)
        if map_match:
            coll_name = map_match.group(1)
            # Ignore standard Object/Array constructors or small known utility maps
            if coll_name not in {'Object', 'Array', 'Promise'} and not has_empty_check(code_clean, coll_name):
                violations.append({
                    'file': file_path,
                    'line': idx,
                    'rule': 'missing_empty_state',
                    'severity': 'warning',
                    'offender': clean_line,
                    'issue': f"Collection '{coll_name}.map(...)' rendered without an explicit empty state fallback check.",
                    'remedy': f"Guard with: `if (!{coll_name} || {coll_name}.length === 0) return <EmptyState />` or ternary fallback.",
                })

        # 3. Unprotected Form Submit Button
        submit_match = next((match for match in SUBMIT_BUTTON_REGEX.finditer(scan_line)
                             if code_line[match.start()].strip()), None)
        if submit_match:
            violations.append({
                'file': file_path,
                'line': idx,
                'rule': 'unprotected_submit_button',
                'severity': 'warning',
                'offender': clean_line,
                'issue': 'Submit button lacks disabled state during loading/submission (risk of double-submit).',
                'remedy': 'Add `disabled={isSubmitting || isLoading}` to prevent race conditions.',
            })

        # 4. Extreme Z-Index
        for z_match in EXTREME_Z_REGEX.finditer(scan_line):
            violations.append({
                'file': file_path,
                'line': idx,
                'rule': 'extreme_z_index',
                'severity': 'warning',
                'offender': z_match.group(0),
                'issue': 'Arbitrary extreme z-index breaks design stacking context.',
                'remedy': 'Use standard z-index scale tokens (e.g. z-10, z-20, z-modal, z-dropdown).',
            })

        # 5. Missing Alt on Image
        image_match = next((match for match in IMG_WITHOUT_ALT_REGEX.finditer(scan_line)
                            if code_line[match.start()].strip()), None)
        if image_match:
            violations.append({
                'file': file_path,
                'line': idx,
                'rule': 'missing_image_alt',
                'severity': 'warning',
                'offender': clean_line,
                'issue': 'Image tag missing alt description for accessibility screen readers.',
                'remedy': 'Add meaningful `alt="Description"` or `alt=""` if purely decorative.',
            })

    return violations

class Style:
    RESET = '\033[0m'
    BOLD = '\033[1m'
    DIM = '\033[2m'
    RED = '\033[31m'
    GREEN = '\033[32m'
    YELLOW = '\033[33m'
    BLUE = '\033[34m'
    MAGENTA = '\033[35m'
    CYAN = '\033[36m'
    WHITE = '\033[37m'

def color(text: str, *styles: str, enabled: bool = True) -> str:
    if not enabled:
        return text
    return "".join(styles) + text + Style.RESET

def install_git_hook(repo_dir: str = '.'):
    hook_dir = os.path.join(repo_dir, '.git', 'hooks')
    if not os.path.isdir(hook_dir):
        print(f"Error: '.git/hooks' directory not found in '{repo_dir}'. Is this a git repository?")
        return False

    hook_path = os.path.join(hook_dir, 'pre-commit')
    hook_script = f"""#!/bin/sh
# StateGuard Pre-commit Hook: Enforce resilient UI states & accessibility
echo "🛡️ StateGuard: Auditing UI state completeness & accessibility..."
python3 {shlex.quote(os.path.abspath(__file__))} .
if [ $? -ne 0 ]; then
  echo "\\n❌ StateGuard: Missing UI states or accessibility violations detected."
  exit 1
fi
"""
    try:
        with open(hook_path, 'x', encoding='utf-8') as f:
            f.write(hook_script)
    except FileExistsError:
        print(f"Error: '{hook_path}' already exists; leaving it unchanged.")
        return False
    os.chmod(hook_path, 0o755)
    print(f"✅ StateGuard: Successfully installed git pre-commit hook to '{hook_path}'")
    return True

def parse_args():
    parser = argparse.ArgumentParser(description="StateGuard - AI UI State & Accessibility Guard")
    parser.add_argument('target_path', nargs='?', default=None, help="Directory or file to audit (default: current directory)")
    parser.add_argument('--path', default=None, help="Alternative flag for path")
    parser.add_argument('--install-hook', action='store_true', help="Install automated git pre-commit hook")
    parser.add_argument('--strict', action='store_true', help="Fail on warnings as well as critical violations")
    parser.add_argument('--no-color', action='store_true', help="Disable colored output")
    parser.add_argument('--json', action='store_true', help="Output as JSON")
    return parser.parse_args()

def main():
    args = parse_args()
    target = args.path or args.target_path or '.'
    use_color = not args.no_color and sys.stdout.isatty() and 'NO_COLOR' not in os.environ

    if args.install_hook:
        success = install_git_hook(target)
        sys.exit(0 if success else 1)

    if not os.path.exists(target):
        print(f"Error: path does not exist: {target}", file=sys.stderr)
        sys.exit(2)

    all_violations = []

    try:
        if os.path.isfile(target):
            all_violations.extend(scan_file(target))
        else:
            for root, dirs, files in os.walk(target):
                dirs[:] = [d for d in dirs if d not in IGNORED_DIRS]
                for f in files:
                    if f.endswith(SUPPORTED_EXTENSIONS):
                        file_path = os.path.join(root, f)
                        all_violations.extend(scan_file(file_path))
    except ValueError as exc:
        print(f'Error: {exc}', file=sys.stderr)
        sys.exit(2)

    if args.json:
        print(json.dumps({
            'total_violations': len(all_violations),
            'critical': sum(1 for v in all_violations if v['severity'] == 'critical'),
            'warnings': sum(1 for v in all_violations if v['severity'] == 'warning'),
            'violations': all_violations,
        }, indent=2))
        has_critical = any(v['severity'] == 'critical' for v in all_violations)
        failed = has_critical or (args.strict and len(all_violations) > 0)
        sys.exit(1 if failed else 0)

    # Human-friendly Terminal Output
    if not all_violations:
        header = color("🛡️ StateGuard: No configured UI-state patterns detected.", Style.BOLD, Style.GREEN, enabled=use_color)
        print(f"\n{header}\n  Review loading, error, and accessibility behavior separately.\n")
        sys.exit(0)

    critical_count = sum(1 for v in all_violations if v['severity'] == 'critical')
    warning_count = sum(1 for v in all_violations if v['severity'] == 'warning')

    header = color(f"\n🛡️ StateGuard: Found {len(all_violations)} UI state & accessibility issue(s) ({critical_count} critical, {warning_count} warnings):", Style.BOLD, Style.RED, enabled=use_color)
    print(f"{header}\n" + "=" * 64)

    for v in all_violations:
        sev_color = Style.RED if v['severity'] == 'critical' else Style.YELLOW
        sev_badge = color(f"[{v['severity'].upper()}]", Style.BOLD, sev_color, enabled=use_color)
        loc = color(f"{v['file']}:{v['line']}", Style.CYAN, enabled=use_color)
        rule_name = color(v['rule'], Style.BOLD, Style.WHITE, enabled=use_color)

        print(f"  • {sev_badge} {rule_name} at {loc}")
        print(f"    Issue   : {v['issue']}")
        print(f"    Offender: {color(v['offender'], Style.DIM, enabled=use_color)}")
        print(f"    💡 Fix  : {color(v['remedy'], Style.GREEN, enabled=use_color)}\n")

    has_critical = any(v['severity'] == 'critical' for v in all_violations)
    failed = has_critical or (args.strict and len(all_violations) > 0)
    sys.exit(1 if failed else 0)

if __name__ == '__main__':
    main()

