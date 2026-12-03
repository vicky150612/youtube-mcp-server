"""Issue #65: the short playlist analysis for SK-05 step 5 (deterministic, NFR-10)."""

from youtube_mcp.models import ConstraintCheck, Video
from youtube_mcp.services.playlist import analyse_playlist

UC1, UC2 = "UC" + "0" * 21 + "1", "UC" + "0" * 21 + "2"


def video(key, seconds, channel="Synthetic A", language="en", channel_id=UC1):
    return Video(f"Analysis{key:03d}", "Synthetic", channel_id, duration_s=seconds,
                 language=language, channel_title=channel)


VIDEOS = [video(1, 180), video(2, 240, "Synthetic B", channel_id=UC2), video(3, 300)]
CHECKS = [ConstraintCheck("a", True, ""), ConstraintCheck("b", True, ""),
          ConstraintCheck("c", False, "")]


def test_analysis_fields():
    a = analyse_playlist(VIDEOS, CHECKS)
    assert (a.video_count, a.total_duration_s, a.shortest_s, a.longest_s) == (3, 720, 180, 300)
    assert (a.mean_s, a.median_s) == (240, 240)
    assert [(s.name, s.videos, s.duration_s) for s in a.channels] == [
        ("Synthetic A", 2, 480), ("Synthetic B", 1, 240)]
    assert [(s.name, s.videos) for s in a.languages] == [("en", 3)]
    assert (a.checks_passed, a.checks_total) == (2, 3)
    assert a.summary == ("3 videos, 12:00 total (3:00 to 5:00 each, median 4:00); 2 channels; "
                         "languages: en 3; 2 of 3 checks passed.")


def test_analysis_is_deterministic_regardless_of_input_order():
    first = analyse_playlist(VIDEOS, CHECKS)
    again = analyse_playlist(list(reversed(VIDEOS)), CHECKS)
    assert first == again
