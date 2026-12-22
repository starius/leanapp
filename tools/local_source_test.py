"""Authored-course identities must match sources, not build artifacts."""
import contextlib
import io
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'content'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from local_source import source_directory, source_pin  # noqa: E402
from build_game import prepare_local_game, clear_local_package  # noqa: E402
from make_source_archive import copy_local_course  # noqa: E402


class LocalSourceTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.course = self.root / 'courses' / 'Example'
        self.course.mkdir(parents=True)
        (self.course / 'Game.lean').write_text('import GameServer\n')

    def test_build_outputs_do_not_change_the_source_identity(self):
        before = source_pin(self.course)
        for file in ['.lake/build/lib/Game.olean', '.i18n/en/Game.pot',
                     'build/result.json', '__pycache__/module.pyc']:
            path = self.course / file
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('generated\n')
        self.assertEqual(source_pin(self.course), before)

    def test_translation_configuration_and_new_lessons_change_the_pin(self):
        before = source_pin(self.course)
        config = self.course / '.i18n/config.json'
        config.parent.mkdir()
        config.write_text('{"sourceLang":"en"}\n')
        configured = source_pin(self.course)
        self.assertNotEqual(configured['rev'], before['rev'])
        self.assertIn('.i18n/config.json', configured['source_files'])
        (self.course / 'Lesson.lean').write_text('theorem example : True := by trivial\n')
        self.assertNotEqual(source_pin(self.course)['rev'], configured['rev'])

    def test_file_boundaries_and_names_are_part_of_the_identity(self):
        before = source_pin(self.course)
        (self.course / 'Game.lean').rename(self.course / 'Other.lean')
        self.assertNotEqual(source_pin(self.course)['rev'], before['rev'])

    def test_relative_directory_cannot_escape_repository(self):
        self.assertEqual(source_directory(self.root, 'courses/Example'), self.course)
        for path in ['../elsewhere', str(self.course), '.', 'missing']:
            with self.subTest(path=path), self.assertRaises(ValueError):
                source_directory(self.root, path)

    def test_source_symlinks_are_rejected_but_build_cache_symlinks_are_ignored(self):
        (self.course / '.lake').symlink_to(self.root, target_is_directory=True)
        source_pin(self.course)
        (self.course / 'Outside.lean').symlink_to(self.root / 'outside')
        with self.assertRaises(ValueError):
            source_pin(self.course)

    def test_manual_rebuild_keeps_dependencies_and_replaces_generated_course_files(self):
        destination = self.root / 'workspace'
        pin = source_pin(self.course)
        prepare_local_game(self.course, destination, pin['rev'])
        for relative in ['.lake/build/lib/lean/Game.olean', '.lake/gamedata/old.json',
                         '.i18n/en/Game.json', '.lake/packages/mathlib/cache']:
            file = destination / relative
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text('old generated output')
        prepare_local_game(self.course, destination, pin['rev'])
        self.assertFalse((destination / '.lake/build').exists())
        self.assertFalse((destination / '.lake/gamedata').exists())
        self.assertFalse((destination / '.i18n/en').exists())
        self.assertTrue((destination / '.lake/packages/mathlib/cache').exists())
        self.assertEqual(source_pin(destination), pin)

    def test_manual_workspace_edits_are_preserved_and_rejected(self):
        destination = self.root / 'workspace'
        pin = source_pin(self.course)
        prepare_local_game(self.course, destination, pin['rev'])
        extra = destination / 'Extra.lean'
        extra.write_text('manual work\n')
        with self.assertRaisesRegex(ValueError, 'fresh --src'):
            prepare_local_game(self.course, destination, pin['rev'])
        self.assertEqual(extra.read_text(), 'manual work\n')

    def test_repacking_removes_only_that_courses_stale_files(self):
        output = self.root / 'output'
        old = output / 'tree/games/local/example/lib/Game.olean'
        peer = output / 'tree/games/upstream/other/lib/Game.olean'
        shared = output / 'tree/lean/core/Init.olean'
        template = output / 'templates/local/example/Game.pot'
        for file in [old, peer, shared, template]:
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text('unchanged')
        clear_local_package(output, 'Local', 'Example')
        self.assertFalse(old.exists())
        self.assertFalse(template.exists())
        self.assertEqual(peer.read_text(), 'unchanged')
        self.assertEqual(shared.read_text(), 'unchanged')

    def test_archived_course_has_the_manual_credits_layout(self):
        (self.course / 'LICENSE').write_text('MIT course notice\n')
        generated = self.course / '.lake/build'
        generated.mkdir(parents=True)
        (generated / 'Game.olean').write_text('not source')
        game = {'owner': 'Local', 'repo': 'Example', 'local_source': 'courses/Example',
                'commit': source_pin(self.course)['rev']}
        original, archived = copy_local_course(self.root, self.root / 'archive', game)
        self.assertEqual(original, self.course)
        self.assertEqual(archived, self.root / 'archive/games/Local__Example')
        self.assertEqual(source_pin(archived), source_pin(original))
        self.assertEqual((archived / 'LICENSE').read_text(), 'MIT course notice\n')
        self.assertFalse((archived / '.lake').exists())


class GitCheckoutTest(unittest.TestCase):
    """In a git checkout a course is its tracked files, as Nix copies them from the flake."""
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.course = self.root / 'courses' / 'Example'
        self.course.mkdir(parents=True)
        (self.course / 'Game.lean').write_text('import GameServer\n')
        (self.course / 'Old.lean').write_text('deleted later\n')
        self.git('init', '-q')
        (self.root / '.gitignore').write_text('/build/\n*~\n')
        self.git('add', '.gitignore', 'courses/Example')
        (self.course / 'Old.lean').unlink()

    def git(self, *args):
        subprocess.run(['git', *args], cwd=self.root, check=True, capture_output=True)

    def pin(self, directory=None):
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors):
            pin = source_pin(directory or self.course)
        return pin, errors.getvalue()

    def test_untracked_files_are_left_out_with_a_warning(self):
        tracked, warning = self.pin()
        self.assertEqual(tracked['source_files'], ['Game.lean'])
        self.assertEqual(warning, '')
        (self.course / 'Lesson.lean').write_text('theorem t : True := trivial\n')
        (self.course / 'Game.lean~').write_text('editor backup\n')
        pin, warning = self.pin()
        self.assertEqual(pin, tracked)
        self.assertIn('git add', warning)
        self.assertIn('Game.lean~, Lesson.lean', warning)
        self.git('add', 'courses/Example/Lesson.lean')
        pin, warning = self.pin()
        self.assertEqual(pin['source_files'], ['Game.lean', 'Lesson.lean'])
        self.assertIn('Game.lean~', warning)
        self.assertNotIn('Lesson.lean', warning)

    def test_same_identity_as_outside_git_for_tracked_files(self):
        tracked, _ = self.pin()
        copy = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, copy)
        shutil.copytree(self.course, copy, dirs_exist_ok=True)
        self.assertEqual(source_pin(copy), tracked)

    def test_reused_workspace_in_a_git_checkout_is_checked_whole(self):
        """an untracked file in the workspace would be packed (Game/**/*.lean): it must not
        hide behind git's file list"""
        pin, _ = self.pin()
        workspace = self.root / 'workspace'
        prepare_local_game(self.course, workspace, pin['rev'])
        self.git('add', 'workspace')
        extra = workspace / 'Game' / 'Extra.lean'
        extra.parent.mkdir()
        extra.write_text('theorem extra : True := trivial\n')
        with self.assertRaisesRegex(ValueError, 'fresh --src'):
            prepare_local_game(self.course, workspace, pin['rev'])
        self.assertTrue(extra.exists())

    def test_untracked_course_and_ignored_workspace(self):
        new = self.root / 'courses' / 'New'
        new.mkdir()
        (new / 'Game.lean').write_text('import GameServer\n')
        pin, warning = self.pin(new)
        self.assertEqual(pin['source_files'], ['Game.lean'])
        self.assertIn('git tracks none', warning)
        workspace = self.root / 'build' / 'Example'
        prepare_local_game(self.course, workspace, self.pin()[0]['rev'])
        pin, warning = self.pin(workspace)
        self.assertEqual(pin, self.pin()[0])
        self.assertEqual(warning, '')


if __name__ == '__main__':
    unittest.main()
