import unittest
import os
import sys

# Add scripts directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
from stateguard import scan_file, has_empty_check, strip_comments

class TestStateGuard(unittest.TestCase):
    def setUp(self):
        self.fixtures_dir = os.path.join(os.path.dirname(__file__), '..', 'fixtures')
        self.sloppy_file = os.path.join(self.fixtures_dir, 'happy_path_sloppy.tsx')
        self.resilient_file = os.path.join(self.fixtures_dir, 'resilient_guarded.tsx')

    def test_scans_sloppy_happy_path_component(self):
        violations = scan_file(self.sloppy_file)
        self.assertTrue(len(violations) >= 4, f"Expected at least 4 violations, got {len(violations)}")

        rules = {v['rule'] for v in violations}
        self.assertIn('inaccessible_click_handler', rules)
        self.assertIn('missing_empty_state', rules)
        self.assertIn('unprotected_submit_button', rules)
        self.assertIn('extreme_z_index', rules)

    def test_scans_resilient_hardened_component(self):
        violations = scan_file(self.resilient_file)
        self.assertEqual(len(violations), 0, f"Expected 0 violations for resilient component, got {len(violations)}")

    def test_has_empty_check_variants(self):
        self.assertTrue(has_empty_check('if (items.length === 0) return <Empty />', 'items'))
        self.assertTrue(has_empty_check('items.length > 0 ? items.map(...) : <Zero />', 'items'))
        self.assertTrue(has_empty_check('if (!users || !users.length)', 'users'))
        self.assertTrue(has_empty_check('if (products.isEmpty)', 'products'))
        self.assertFalse(has_empty_check('return items.map(i => i.name)', 'items'))
        self.assertFalse(has_empty_check('otherItems.length === 0', 'items'))

    def test_strip_comments(self):
        code = """
        // this is a line comment with items.length === 0
        /* block comment with items.length === 0 */
        const x = items.map(i => i);
        """
        stripped = strip_comments(code)
        self.assertNotIn('line comment', stripped)
        self.assertNotIn('block comment', stripped)
        self.assertIn('const x = items.map', stripped)

    def test_empty_checks_inside_strings_do_not_hide_missing_states(self):
        code = 'const url = "https://example.test"; if (items.length === 0) return null;'
        self.assertTrue(has_empty_check(strip_comments(code), 'items'))
        code = 'const hint = "items.length === 0"; return items.map(render);'
        self.assertFalse(has_empty_check(strip_comments(code), 'items'))

    def test_does_not_report_code_inside_comments_or_strings(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'component.tsx'
            source.write_text('/*\n'
                              '<img src="a.png" />\n'
                              '<div onClick={run}>x</div>\n'
                              'items.map(render); // z-9999\n'
                              '*/\n'
                              'const example = "<img src=\\"example.png\\" />";\n'
                              'const hint = "items.map(render)";\n'
                              'return <img src="real.png" />; // items.map(render) z-9999\n'
                              '<button type="submit">Save</button>\n'
                              '<div className="z-9999" />\n'
                              'const fake = "<img />"; return <img src="another.png" />;\n')
            findings = scan_file(str(source))
            self.assertEqual([(item['rule'], item['line']) for item in findings], [
                ('missing_image_alt', 8),
                ('unprotected_submit_button', 9),
                ('extreme_z_index', 10),
                ('missing_image_alt', 11),
            ])

    def test_detects_image_without_alt(self):
        import tempfile
        with tempfile.NamedTemporaryFile('w', suffix='.tsx', delete=False) as f:
            f.write('<img src="/banner.png" className="w-full" />\n')
            temp_path = f.name
        try:
            violations = scan_file(temp_path)
            self.assertEqual(len(violations), 1)
            self.assertEqual(violations[0]['rule'], 'missing_image_alt')
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

    def test_data_alt_does_not_replace_an_image_alt_attribute(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'component.tsx'
            source.write_text('<img src="a.png" data-alt="description" />\n'
                              '<img src="b.png" alt="" />\n')
            findings = [v for v in scan_file(str(source)) if v['rule'] == 'missing_image_alt']
            self.assertEqual([v['line'] for v in findings], [1])

    def test_aria_disabled_does_not_disable_submit_buttons(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'component.tsx'
            source.write_text('<button aria-disabled="true" type = "submit">Save</button>\n'
                              '<button disabled type="submit">Save</button>\n'
                              "<button type={'submit'}>Save</button>\n")
            findings = [v for v in scan_file(str(source)) if v['rule'] == 'unprotected_submit_button']
            self.assertEqual([v['line'] for v in findings], [1, 3])

    def test_reports_complete_extreme_z_index_classes(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'component.tsx'
            source.write_text('<div className="z-[9999] z-1000 z-50 z-1000suffix" />\n')
            findings = [v['offender'] for v in scan_file(str(source)) if v['rule'] == 'extreme_z_index']
            self.assertEqual(findings, ['z-[9999]', 'z-1000'])

    def test_hook_installation_preserves_existing_hook(self):
        import tempfile
        from pathlib import Path
        from stateguard import install_git_hook
        with tempfile.TemporaryDirectory() as directory:
            hooks = Path(directory) / '.git' / 'hooks'
            hooks.mkdir(parents=True)
            self.assertTrue(install_git_hook(directory))
            hook = hooks / 'pre-commit'
            original = hook.read_text()
            self.assertIn(os.path.abspath(__import__('stateguard').__file__), original)
            self.assertFalse(install_git_hook(directory))
            self.assertEqual(hook.read_text(), original)

    def test_interactive_container_needs_keyboard_attributes(self):
        import tempfile
        from pathlib import Path
        cases = [
            ('<div role="button" onClick={handleClick}>Go</div>', True),
            ('<div tabIndex={0} onClick={handleClick}>Go</div>', True),
            ('<div role="button" tabIndex={0} onClick={handleClick}>Go</div>', True),
            ('<div role="button" tabIndex={0} onKeyDown={handleKey} onClick={handleClick}>Go</div>', False),
        ]
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'component.tsx'
            for content, expected in cases:
                with self.subTest(content=content):
                    source.write_text(content)
                    rules = {item['rule'] for item in scan_file(str(source))}
                    self.assertEqual('inaccessible_click_handler' in rules, expected)

    def test_common_items_name_is_not_skipped(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'component.tsx'
            source.write_text('const view = items.map(item => item.name);\n')
            rules = {item['rule'] for item in scan_file(str(source))}
            self.assertIn('missing_empty_state', rules)

    def test_missing_target_does_not_pass(self):
        import subprocess
        script = os.path.abspath(__import__('stateguard').__file__)
        result = subprocess.run([sys.executable, script, '/missing-target-xyz'],
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('path does not exist', result.stderr)

    def test_unreadable_component_does_not_produce_a_clean_audit(self):
        import subprocess
        import tempfile
        from pathlib import Path
        script = os.path.abspath(__import__('stateguard').__file__)
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / 'broken.tsx').write_bytes(b'\xff')
            result = subprocess.run([sys.executable, script, directory],
                                    capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn('Cannot scan', result.stderr)

if __name__ == '__main__':
    unittest.main()
