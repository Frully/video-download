import importlib.util
import sys
import unittest
from pathlib import Path


SCRIPT_PATH = Path(__file__).parents[1] / "scripts" / "download.py"
SPEC = importlib.util.spec_from_file_location("video_download", SCRIPT_PATH)
VIDEO_DOWNLOAD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = VIDEO_DOWNLOAD
SPEC.loader.exec_module(VIDEO_DOWNLOAD)


class FakeResponse:
    def __init__(self, url, content_type="video/mp4"):
        self.url = url
        self.headers = {"content-type": content_type}


class DouyinResponseFilterTest(unittest.TestCase):
    def test_classifies_separate_video_and_audio_tracks(self):
        video = FakeResponse(
            "https://example.douyinvod.com/video/tos/media-video-avc1/"
            "?mime_type=video_mp4"
        )
        audio = FakeResponse(
            "https://example.douyinvod.com/video/tos/media-audio-und-mp4a/"
            "?mime_type=video_mp4"
        )
        self.assertEqual(
            VIDEO_DOWNLOAD.classify_douyin_media_response(video), "video")
        self.assertEqual(
            VIDEO_DOWNLOAD.classify_douyin_media_response(audio), "audio")

    def test_accepts_video_track(self):
        response = FakeResponse(
            "https://example.douyinvod.com/video/tos/media-video-avc1/"
            "?mime_type=video_mp4"
        )
        self.assertTrue(VIDEO_DOWNLOAD.is_douyin_video_response(response))

    def test_rejects_audio_track_mislabeled_as_video_mp4(self):
        response = FakeResponse(
            "https://example.douyinvod.com/video/tos/media-audio-und-mp4a/"
            "?mime_type=video_mp4"
        )
        self.assertFalse(VIDEO_DOWNLOAD.is_douyin_video_response(response))

    def test_rejects_non_douyin_cdn(self):
        response = FakeResponse(
            "https://example.com/video/tos/media-video-avc1/?mime_type=video_mp4"
        )
        self.assertFalse(VIDEO_DOWNLOAD.is_douyin_video_response(response))


if __name__ == "__main__":
    unittest.main()
