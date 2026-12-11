from engine.tasks.captions import Caption, to_srt


def test_to_srt_formats_timestamps():
    srt = to_srt(
        [
            Caption(0.0, 1.5, "hello"),
            Caption(3661.25, 3662.0, "world"),
        ]
    )
    assert "00:00:00,000 --> 00:00:01,500" in srt
    assert "01:01:01,250 --> 01:01:02,000" in srt
    assert srt.startswith("1\n")
    assert srt.strip().endswith("world")


def test_to_srt_empty():
    assert to_srt([]) == ""
