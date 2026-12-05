from types import SimpleNamespace
import unittest

from ui import LitePlayerApp


class FakeVar:
    def __init__(self):
        self.value = None

    def set(self, value):
        self.value = value

    def get(self):
        return self.value


class SeekTests(unittest.TestCase):
    def make_app(self):
        app = LitePlayerApp.__new__(LitePlayerApp)
        app.seek_dragging = False
        app.position = 10.0
        app.duration = 100.0
        app.playing = True
        app.ended = False
        app.seek_var = FakeVar()
        app.time_text = FakeVar()
        app.update_play_button = lambda: None
        app.root = SimpleNamespace(focus_set=lambda: None)
        app.seek_calls = []
        app.backend = SimpleNamespace(seek=app.seek_calls.append)
        return app

    def test_dragging_blocks_periodic_slider_updates(self):
        app = self.make_app()
        app.on_seek_press(None)
        self.assertTrue(app.seek_dragging)
        app.update_time({"position": 20.0, "duration": 100.0, "paused": False},
                        detailed=False)
        self.assertIsNone(app.seek_var.value)  # not overwritten mid-drag

        app.seek_var.set(500.0)  # user drags to 50%
        app.on_seek_commit(None)
        self.assertFalse(app.seek_dragging)
        self.assertEqual(app.seek_calls, [50.0])  # 50% of 100 s
        self.assertEqual(app.position, 50.0)

    def test_updates_resume_after_commit(self):
        app = self.make_app()
        app.on_seek_press(None)
        app.seek_var.set(500.0)
        app.on_seek_commit(None)
        app.update_time({"position": 20.0, "duration": 100.0, "paused": False},
                        detailed=False)
        self.assertEqual(app.seek_var.value, 200.0)

    def test_slider_follows_playback_when_not_dragging(self):
        app = self.make_app()
        app.update_time({"position": 25.0, "duration": 100.0, "paused": False},
                        detailed=False)
        self.assertEqual(app.seek_var.value, 250.0)

    def test_commit_clamps_ratio(self):
        app = self.make_app()
        app.on_seek_press(None)
        app.seek_var.set(1500.0)  # beyond the end
        app.on_seek_commit(None)
        self.assertEqual(app.seek_calls, [100.0])


if __name__ == "__main__":
    unittest.main()
