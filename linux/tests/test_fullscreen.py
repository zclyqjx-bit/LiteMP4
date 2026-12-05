from types import SimpleNamespace
import unittest

from ui import LitePlayerApp


class FakeWidget:
    def __init__(self, height=70):
        self.calls = []
        self._height = height

    def pack(self, **kwargs):
        self.calls.append(("pack", kwargs))

    def pack_forget(self):
        self.calls.append(("pack_forget",))

    def place(self, **kwargs):
        self.calls.append(("place", kwargs))

    def place_forget(self):
        self.calls.append(("place_forget",))

    def lift(self):
        self.calls.append(("lift",))

    def winfo_reqheight(self):
        return self._height

    def forget_count(self):
        return self.calls.count(("pack_forget",))


class FakeRoot:
    def __init__(self):
        self.attrs = []

    def attributes(self, *args):
        self.attrs.append(args)

    def winfo_height(self):
        return 600

    def winfo_rooty(self):
        return 0


class FullscreenTests(unittest.TestCase):
    def make_app(self):
        app = LitePlayerApp.__new__(LitePlayerApp)
        app.root = FakeRoot()
        app.titlebar = FakeWidget()
        app.statusbar = FakeWidget()
        app.controls = FakeWidget()
        app.content = FakeWidget()
        app.fullscreen = False
        app.closing = False
        app.topmost = False
        app.playlist_visible = True
        app.playlist_before_fullscreen = False
        app.controls_overlay = False
        app.apply_playlist_visibility = lambda: None
        return app

    def test_enter_fullscreen_hides_all_chrome(self):
        app = self.make_app()
        app.toggle_fullscreen()
        self.assertTrue(app.fullscreen)
        for widget in (app.titlebar, app.statusbar, app.controls):
            self.assertEqual(widget.forget_count(), 1)
        self.assertFalse(app.controls_overlay)
        self.assertFalse(app.playlist_visible)
        self.assertIn(("-fullscreen", True), app.root.attrs)

    def test_exit_fullscreen_restores_chrome_in_order(self):
        app = self.make_app()
        app.toggle_fullscreen()
        app.toggle_fullscreen()
        self.assertFalse(app.fullscreen)
        self.assertEqual(app.titlebar.calls[-1], ("pack", {"fill": "x"}))
        self.assertEqual(app.statusbar.calls[-1][0], "pack")
        self.assertEqual(app.controls.calls[-1][0], "pack")
        self.assertEqual(app.content.calls[-1][0], "pack")
        self.assertTrue(app.playlist_visible)

    def test_bottom_hover_shows_and_leaving_hides_overlay(self):
        app = self.make_app()
        app.toggle_fullscreen()
        app.on_fullscreen_motion(SimpleNamespace(y_root=590))
        self.assertTrue(app.controls_overlay)
        self.assertIn(("place", {"relx": 0.0, "rely": 1.0,
                                 "relwidth": 1.0, "anchor": "sw"}), app.controls.calls)
        app.on_fullscreen_motion(SimpleNamespace(y_root=100))
        self.assertFalse(app.controls_overlay)
        self.assertIn(("place_forget",), app.controls.calls)

    def test_motion_outside_fullscreen_is_ignored(self):
        app = self.make_app()
        app.on_fullscreen_motion(SimpleNamespace(y_root=590))
        self.assertFalse(app.controls_overlay)
        self.assertEqual(app.controls.calls, [])

    def test_overlay_stays_while_hovering_control_area(self):
        app = self.make_app()
        app.toggle_fullscreen()
        app.on_fullscreen_motion(SimpleNamespace(y_root=595))
        app.on_fullscreen_motion(SimpleNamespace(y_root=560))  # still bottom zone
        self.assertTrue(app.controls_overlay)


if __name__ == "__main__":
    unittest.main()
