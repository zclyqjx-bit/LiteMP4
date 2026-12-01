"""Detect black video frames after pause/resume without moving the window."""
from pathlib import Path
import subprocess
import sys
import time

import win32con
import win32gui

from ui_smoke_test import ARTIFACTS, EXE, activate, capture, click, find_window, video_crop
from error_smoke_test import automation_text
from generate_sample import generate
from mpv_smoke_test import position_seconds
from video_click_smoke_test import CLICK_WAIT, assert_playing, assert_paused, module_loaded, video_center


def send_key(hwnd: int, vk: int) -> None:
    for message in (win32con.WM_KEYDOWN, win32con.WM_KEYUP):
        result = win32gui.SendMessageTimeout(hwnd, message, vk, 0, 0, 3000)
        assert result[0], f"Key message timed out: {vk}"


def assert_video_visible(hwnd: int, name: str) -> None:
    image = video_crop(capture(hwnd, name + ".png")).convert("RGB")
    pixels = image.tobytes()
    bright_pixels = sum(1 for index in range(0, len(pixels), 3)
                        if max(pixels[index], pixels[index + 1], pixels[index + 2]) > 80)
    assert bright_pixels > 200, (
        f"Video appears black ({bright_pixels} bright pixels): {name}.png")


def toggle_playback(hwnd: int, use_mouse: bool, use_button: bool = False) -> None:
    if use_button:
        left, top, right, bottom = win32gui.GetWindowRect(hwnd)
        click(left + 38, bottom - 40)
        time.sleep(0.15)
    elif use_mouse:
        x, y = video_center(hwnd)
        click(x, y)
        time.sleep(CLICK_WAIT)
    else:
        send_key(hwnd, win32con.VK_SPACE)


def test_pause_resume_render(path: Path, require_mpv: bool = False, use_mouse: bool = False,
                             use_button: bool = False) -> None:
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
        assert_video_visible(hwnd, backend + "-before-pause")

        for cycle, pause_seconds in enumerate((0.6, 3.0, 6.0), 1):
            toggle_playback(hwnd, use_mouse, use_button)
            time.sleep(pause_seconds)
            assert_paused(hwnd)
            toggle_playback(hwnd, use_mouse, use_button)
            time.sleep(0.9)
            assert_playing(hwnd)
            assert_video_visible(hwnd, f"{backend}-resumed-{cycle}")
            print(f"PASS: {backend} pause/resume cycle {cycle} renders video without window movement")
        assert process.poll() is None, "Player crashed during pause/resume rendering"
    finally:
        if hwnd is not None and process.poll() is None:
            win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
        try:
            process.wait(timeout=12)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)
            raise AssertionError("Pause/resume render test player did not close")
        assert process.returncode == 0, process.returncode


if __name__ == "__main__":
    ARTIFACTS.mkdir(exist_ok=True)
    require_mpv = "--require-mpv" in sys.argv
    use_mouse = "--mouse" in sys.argv
    use_button = "--button" in sys.argv
    arguments = [argument for argument in sys.argv[1:]
                 if argument not in ("--require-mpv", "--mouse", "--button")]
    if len(arguments) > 1:
        raise SystemExit("Usage: python tests/pause_resume_render_test.py [--require-mpv] [--mouse|--button] [video.mp4]")
    if arguments:
        sample = Path(arguments[0]).resolve()
    else:
        sample = ARTIFACTS / "pause-resume-render.mp4"
        if not sample.exists():
            generate(sample, duration=20)
    test_pause_resume_render(sample, require_mpv=require_mpv, use_mouse=use_mouse,
                             use_button=use_button)
    print(f"PASS: pause/resume rendering and graceful shutdown: {sample.name}")
