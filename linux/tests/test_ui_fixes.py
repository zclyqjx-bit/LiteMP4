from pathlib import Path
from types import SimpleNamespace
import tempfile
import time
import unittest

from ui import LitePlayerApp


class DoubleClickTests(unittest.TestCase):
    def make_app(self):
        app = LitePlayerApp.__new__(LitePlayerApp)
        app.playlist = ["a.mp4", "b.mp4", "c.mp4"]
        app.current_index = 0
        app.open_calls = []
        app.listbox = SimpleNamespace(nearest=lambda _y: 2)
        app.root = SimpleNamespace(focus_set=lambda: None)
        app.open_current = lambda: app.open_calls.append(app.current_index)
        return app

    def test_double_click_preserves_playlist(self):
        app = self.make_app()
        app.play_item_at(SimpleNamespace(y=10))
        self.assertEqual(app.current_index, 2)
        self.assertEqual(app.playlist, ["a.mp4", "b.mp4", "c.mp4"])
        self.assertEqual(app.open_calls, [2])

    def test_double_click_same_item_does_not_restart(self):
        app = self.make_app()
        app.current_index = 2
        app.play_item_at(SimpleNamespace(y=10))
        self.assertEqual(app.open_calls, [])
        self.assertEqual(len(app.playlist), 3)


class ExpandDroppedTests(unittest.TestCase):
    def test_folder_expansion_uses_natural_order(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "sub").mkdir()
            (root / "b.mp4").touch()
            (root / "sub" / "a.mp4").touch()
            (root / "skip.txt").touch()
            result = LitePlayerApp.expand_dropped([str(root)])
            self.assertEqual([Path(p).name for p in result], ["a.mp4", "b.mp4"])

    def test_plain_files_pass_through(self):
        self.assertEqual(LitePlayerApp.expand_dropped(["/nonexistent/x.mp4"]),
                         ["/nonexistent/x.mp4"])


class SyncExternalPathTests(unittest.TestCase):
    def make_app(self, playlist, current=0):
        app = LitePlayerApp.__new__(LitePlayerApp)
        app.playlist = list(playlist)
        app.current_index = current
        app.current_path = playlist[current]
        app.switch_time = 0.0
        app.quality_applied = True
        app.ended = True
        app.playing = False
        app.update_file_title = lambda: None
        app.update_playlist_view = lambda: None
        app.update_play_button = lambda: None
        return app

    def test_adopts_new_file_dropped_on_video_surface(self):
        with tempfile.TemporaryDirectory() as directory:
            other = Path(directory) / "other.mp4"
            other.touch()
            app = self.make_app(["a.mp4", "b.mp4"])
            app.sync_external_path(str(other))
            self.assertEqual(app.playlist, [str(other)])
            self.assertEqual(app.current_path, str(other))
            self.assertEqual(app.current_index, 0)
            self.assertFalse(app.quality_applied)
            self.assertFalse(app.ended)
            self.assertTrue(app.playing)

    def test_existing_playlist_entry_is_selected_not_duplicated(self):
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory) / "a.mp4"
            second = Path(directory) / "b.mp4"
            first.touch()
            second.touch()
            app = self.make_app([str(first), str(second)])
            app.sync_external_path(str(second))
            self.assertEqual(app.playlist, [str(first), str(second)])
            self.assertEqual(app.current_index, 1)
            self.assertEqual(app.current_path, str(second))

    def test_grace_period_ignores_stale_path(self):
        with tempfile.TemporaryDirectory() as directory:
            other = Path(directory) / "other.mp4"
            other.touch()
            app = self.make_app(["a.mp4"])
            app.switch_time = time.monotonic()
            app.sync_external_path(str(other))
            self.assertEqual(app.current_path, "a.mp4")
            self.assertEqual(app.playlist, ["a.mp4"])

    def test_same_path_is_ignored(self):
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory) / "a.mp4"
            first.touch()
            app = self.make_app([str(first)])
            app.sync_external_path(str(first))
            self.assertEqual(app.current_index, 0)
            self.assertEqual(app.playlist, [str(first)])


class PauseBackend:
    def __init__(self):
        self.paused = False
        self.seek_calls = []

    def get(self, name, default=None):
        return self.paused if name == "pause" else default

    def set_paused(self, value):
        self.paused = value

    def seek(self, position):
        self.seek_calls.append(position)


class PlayButtonStateTests(unittest.TestCase):
    def make_app(self):
        app = LitePlayerApp.__new__(LitePlayerApp)
        app.backend = PauseBackend()
        app.ended = False
        app.playing = True
        app.playlist = ["a.mp4"]
        app.cancel_video_click = lambda: None
        app.button_states = []
        app.update_play_button = lambda: app.button_states.append(app.playing)
        return app

    def test_pause_updates_button_immediately(self):
        app = self.make_app()
        app.toggle_play()
        self.assertTrue(app.backend.paused)
        self.assertFalse(app.playing)
        self.assertEqual(app.button_states[-1], False)
        app.toggle_play()
        self.assertFalse(app.backend.paused)
        self.assertTrue(app.playing)
        self.assertEqual(app.button_states[-1], True)

    def test_replay_after_end_sets_playing(self):
        app = self.make_app()
        app.ended = True
        app.playing = False
        app.toggle_play()
        self.assertFalse(app.ended)
        self.assertTrue(app.playing)
        self.assertFalse(app.backend.paused)
        self.assertEqual(app.backend.seek_calls, [0])
        self.assertEqual(app.button_states[-1], True)


class ActivateFocusTests(unittest.TestCase):
    def test_activate_returns_focus_before_running_command(self):
        app = LitePlayerApp.__new__(LitePlayerApp)
        calls = []
        app.root = SimpleNamespace(focus_set=lambda: calls.append("focus"))
        app.activate(lambda: calls.append("command"))
        self.assertEqual(calls, ["focus", "command"])


if __name__ == "__main__":
    unittest.main()
