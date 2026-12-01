"""Verify video rendering after minimizing to the tray and restoring."""
from pathlib import Path
import subprocess
import sys
import time

import win32con
import win32gui

from ui_smoke_test import ARTIFACTS, EXE, activate, find_window
from error_smoke_test import automation_text
from generate_sample import generate
from mpv_smoke_test import position_seconds
from pause_resume_render_test import assert_video_visible, send_key
from tray_smoke_test import minimize, restore_left
from video_click_smoke_test import assert_paused, assert_playing, module_loaded


def test_tray_restore_render(path: Path, require_mpv: bool = False) -> None:
    process = subprocess.Popen([str(EXE), str(path)])
    hwnd = None
    backend = "mpv" if require_mpv else "native"
    try:
        hwnd = find_window(process, timeout=25)
        activate(hwnd)
        deadline = time.time() + 35
        while time.time() < deadline:
            text = automation_text(hwnd)
            if "无法播放此视频" in text:
                raise AssertionError(text)
            if "❚❚" in text and position_seconds(text) >= 1:
                break
            time.sleep(0.4)
        else:
            raise AssertionError("Playback did not start: " + automation_text(hwnd))
        if require_mpv:
            assert module_loaded(process.pid, "libmpv-2.dll"), "Test did not use libmpv"

        for cycle, hidden_seconds in enumerate((1.0, 3.0), 1):
            before_bounds = win32gui.GetWindowRect(hwnd)
            minimize(hwnd)
            time.sleep(hidden_seconds)
            restore_left(hwnd)
            time.sleep(2.0)
            assert_playing(hwnd)
            assert win32gui.GetWindowRect(hwnd) == before_bounds, "Final window bounds changed after restore"
            assert_video_visible(hwnd, f"{backend}-tray-restored-{cycle}")
            print(f"PASS: {backend} tray restore cycle {cycle} renders with unchanged final bounds")

        send_key(hwnd, win32con.VK_SPACE)
        time.sleep(0.6)
        assert_paused(hwnd)
        minimize(hwnd)
        time.sleep(1.0)
        restore_left(hwnd)
        time.sleep(0.8)
        assert_paused(hwnd)
        assert_video_visible(hwnd, backend + "-tray-restored-paused")
        print(f"PASS: {backend} tray restore preserves paused state and renders with unchanged final bounds")
        assert process.poll() is None, "Player crashed during tray restore rendering"
    finally:
        if hwnd is not None and process.poll() is None:
            win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
        try:
            process.wait(timeout=12)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)
            raise AssertionError("Tray restore render test player did not close")
        assert process.returncode == 0, process.returncode


if __name__ == "__main__":
    ARTIFACTS.mkdir(exist_ok=True)
    require_mpv = "--require-mpv" in sys.argv
    arguments = [argument for argument in sys.argv[1:] if argument != "--require-mpv"]
    if len(arguments) > 1:
        raise SystemExit("Usage: python tests/tray_restore_render_test.py [--require-mpv] [video.mp4]")
    if arguments:
        sample = Path(arguments[0]).resolve()
    else:
        sample = ARTIFACTS / "pause-resume-render.mp4"
        if not sample.exists():
            generate(sample, duration=20)
    test_tray_restore_render(sample, require_mpv=require_mpv)
    print(f"PASS: tray restore rendering and graceful shutdown: {sample.name}")
