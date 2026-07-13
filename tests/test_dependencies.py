import contextlib
import importlib.util
import io
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest import mock


SCRIPT_PATH = Path(__file__).parents[1] / 'scripts' / 'download.py'
SPEC = importlib.util.spec_from_file_location('video_download_dependencies', SCRIPT_PATH)
VIDEO_DOWNLOAD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = VIDEO_DOWNLOAD
SPEC.loader.exec_module(VIDEO_DOWNLOAD)


class DependencyScopeTest(unittest.TestCase):
    def test_platform_scopes_only_include_needed_dependencies(self):
        self.assertEqual(
            VIDEO_DOWNLOAD._dependency_keys_for_scope('xiaohongshu'),
            ['playwright', 'chromium'],
        )
        self.assertEqual(
            VIDEO_DOWNLOAD._dependency_keys_for_scope('tiktok'),
            ['playwright', 'ffprobe'],
        )

    def test_tiktok_ytdlp_fallback_extends_preflight(self):
        with mock.patch.dict(
            os.environ,
            {'VIDEO_DOWNLOAD_TIKTOK_ALLOW_YTDLP_FALLBACK': '1'},
            clear=False,
        ):
            keys = VIDEO_DOWNLOAD._dependency_keys_for_scope('tiktok')
        self.assertEqual(keys, ['playwright', 'ffprobe', 'yt-dlp', 'ffmpeg'])

    def test_unknown_scope_is_rejected(self):
        with self.assertRaises(ValueError):
            VIDEO_DOWNLOAD._dependency_keys_for_scope('unknown')


class YtDlpResolutionTest(unittest.TestCase):
    def test_current_python_environment_wins_over_path_binary(self):
        completed = subprocess.CompletedProcess([], 0, stdout='2026.7.4\n')
        with mock.patch.object(VIDEO_DOWNLOAD.subprocess, 'run', return_value=completed) as run:
            with mock.patch.object(VIDEO_DOWNLOAD.shutil, 'which', return_value='/usr/bin/yt-dlp'):
                command = VIDEO_DOWNLOAD.get_ytdlp_command()

        self.assertEqual(command, [sys.executable, '-m', 'yt_dlp'])
        run.assert_called_once()

    def test_path_binary_is_fallback_when_module_is_missing(self):
        failure = subprocess.CalledProcessError(1, ['python', '-m', 'yt_dlp'])
        with mock.patch.object(VIDEO_DOWNLOAD.subprocess, 'run', side_effect=failure):
            with mock.patch.object(
                VIDEO_DOWNLOAD.shutil, 'which', return_value='/usr/local/bin/yt-dlp'
            ):
                command = VIDEO_DOWNLOAD.get_ytdlp_command()

        self.assertEqual(command, ['/usr/local/bin/yt-dlp'])


class DependencyReportingTest(unittest.TestCase):
    def setUp(self):
        self.missing = VIDEO_DOWNLOAD.DependencyStatus(
            key='ffmpeg',
            name='FFmpeg',
            available=False,
            detail='PATH 中未找到可执行文件',
            install_hint='brew install ffmpeg',
        )
        self.warning = VIDEO_DOWNLOAD.DependencyStatus(
            key='js-runtime',
            name='JavaScript runtime',
            available=False,
            detail='未找到',
            install_hint='安装 Deno',
            required=False,
        )

    def test_preflight_fails_fast_with_actionable_hint(self):
        stderr = io.StringIO()
        with mock.patch.object(VIDEO_DOWNLOAD, 'check_dependencies', return_value=[self.missing]):
            with contextlib.redirect_stderr(stderr):
                ready = VIDEO_DOWNLOAD.ensure_dependencies('bilibili')

        self.assertFalse(ready)
        output = stderr.getvalue()
        self.assertIn('bilibili 下载所需依赖不完整', output)
        self.assertIn('brew install ffmpeg', output)
        self.assertIn('doctor bilibili', output)

    def test_recommended_dependency_warns_without_blocking(self):
        stderr = io.StringIO()
        with mock.patch.object(VIDEO_DOWNLOAD, 'check_dependencies', return_value=[self.warning]):
            with contextlib.redirect_stderr(stderr):
                ready = VIDEO_DOWNLOAD.ensure_dependencies('generic')

        self.assertTrue(ready)
        self.assertIn('依赖提醒', stderr.getvalue())

    def test_doctor_reports_ready_with_warnings(self):
        stdout = io.StringIO()
        with mock.patch.object(VIDEO_DOWNLOAD, 'check_dependencies', return_value=[self.warning]):
            with contextlib.redirect_stdout(stdout):
                ready = VIDEO_DOWNLOAD.print_dependency_report('generic')

        self.assertTrue(ready)
        self.assertIn('DEPENDENCIES_READY_WITH_WARNINGS:generic', stdout.getvalue())

    def test_broken_ffmpeg_binary_is_not_reported_as_available(self):
        completed = subprocess.CompletedProcess([], 1, stderr='broken')
        with mock.patch.object(VIDEO_DOWNLOAD.shutil, 'which', return_value='/bin/ffmpeg'):
            with mock.patch.object(VIDEO_DOWNLOAD.subprocess, 'run', return_value=completed):
                status = VIDEO_DOWNLOAD._check_executable('ffmpeg', 'FFmpeg')

        self.assertFalse(status.available)
        self.assertIn('无法正常运行', status.detail)


class BrowserConfigurationTest(unittest.TestCase):
    def test_custom_chrome_path_applies_to_headless_and_headed_launches(self):
        with mock.patch.dict(
            os.environ, {'VIDEO_DOWNLOAD_CHROME_PATH': '/custom/chrome'}, clear=False
        ):
            self.assertEqual(
                VIDEO_DOWNLOAD.browser_launch_kwargs(True),
                {'headless': True, 'executable_path': '/custom/chrome'},
            )
            self.assertEqual(
                VIDEO_DOWNLOAD.browser_launch_kwargs(False),
                {'headless': False, 'executable_path': '/custom/chrome'},
            )

    def test_invalid_custom_chrome_path_is_reported(self):
        with mock.patch.dict(
            os.environ, {'VIDEO_DOWNLOAD_CHROME_PATH': '/missing/chrome'}, clear=False
        ):
            with mock.patch.object(VIDEO_DOWNLOAD.os.path, 'isfile', return_value=False):
                status = VIDEO_DOWNLOAD._check_chromium()

        self.assertFalse(status.available)
        self.assertIn('自定义浏览器不可执行', status.detail)


class MainPreflightTest(unittest.TestCase):
    def test_download_stops_before_network_work_when_preflight_fails(self):
        argv = [
            str(SCRIPT_PATH),
            'https://www.bilibili.com/video/BV1example',
        ]
        with mock.patch.object(sys, 'argv', argv):
            with mock.patch.object(VIDEO_DOWNLOAD, 'ensure_dependencies', return_value=False):
                with mock.patch.object(VIDEO_DOWNLOAD, 'download_bilibili') as download:
                    with self.assertRaises(SystemExit) as raised:
                        VIDEO_DOWNLOAD.main()

        self.assertEqual(raised.exception.code, VIDEO_DOWNLOAD.DEPENDENCY_ERROR_EXIT_CODE)
        download.assert_not_called()


if __name__ == '__main__':
    unittest.main()
