from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest

from ui import LitePlayerApp


class PlaylistDropTests(unittest.TestCase):
    def make_app(self, first):
        app = LitePlayerApp.__new__(LitePlayerApp)
        app.playlist = [first]
        app.current_index = 0
        app.current_path = first
        app.playing = True
        app.update_playlist_view = lambda: None
        app.open_calls = []

        def open_current():
            app.current_path = app.playlist[app.current_index]
            app.open_calls.append(app.current_path)

        app.open_current = open_current
        return app

    def test_playlist_drop_appends_and_video_drop_replaces(self):
        with tempfile.TemporaryDirectory() as staging:
            root = Path(staging)
            paths = []
            for name in ("a.mp4", "b.mp4", "c.mp4"):
                path = root / name
                path.touch()
                paths.append(str(path.resolve()))
            app = self.make_app(paths[0])
            app.root = SimpleNamespace(
                tk=SimpleNamespace(splitlist=lambda data: tuple(data.split("|"))))
            event = SimpleNamespace(data="|".join(paths[1:]))

            app.on_playlist_drop(event)
            self.assertEqual(app.playlist, paths)
            self.assertEqual(app.current_index, 0)
            self.assertEqual(app.current_path, paths[0])
            self.assertTrue(app.playing)
            self.assertEqual(app.open_calls, [])

            replacement = self.make_app(paths[0])
            replacement.root = app.root
            replacement.on_drop(event)
            self.assertEqual(replacement.playlist, paths[1:])
            self.assertEqual(replacement.current_index, 0)
            self.assertEqual(replacement.open_calls, [paths[1]])


if __name__ == "__main__":
    unittest.main()
