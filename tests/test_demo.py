"""Offline checks for the narrated sample, independent of Chromium and Piper."""

import json
from pathlib import Path
from types import ModuleType

import pytest

from debt_capacity.excel import workbook
from debt_capacity.models import load_case
from debt_capacity.report import Report, aud, ratio

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def recorder(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import record_demo

    return record_demo


def test_story_matches_sample(recorder: ModuleType) -> None:
    scenes = json.loads((ROOT / "scripts/demo_narration.json").read_text(encoding="utf-8"))
    assert 7 <= len(scenes) <= 10
    assert len({s["id"] for s in scenes}) == len(scenes)
    assert scenes[0]["id"] == "intro" and scenes[-1]["id"] == "outro"
    for scene in scenes:
        assert callable(getattr(recorder.Walkthrough, scene["action"]))
        assert 0 < len(scene["caption"]) <= 65
        assert len(scene["narration"].splitlines()) == 1  # One Piper clip per line.

    report = Report(load_case(ROOT / "cases/sample_acquisition.yaml"))
    captions = {s["id"]: s["caption"] for s in scenes}
    assert aud(report.debt) in captions["capacity"]
    assert list(report.limits) == ["Leverage", "DSCR", "ICR"]  # Cursor order on the chart.
    assert report.covenants["DSCR headroom"].iloc[0] == pytest.approx(0)
    assert report.stress["Breaches"].tolist() == ["None", "DSCR", "DSCR, Leverage", "DSCR"]


def test_workbook_preview(recorder: ModuleType, tmp_path: Path) -> None:
    report = Report(load_case(ROOT / "cases/sample_acquisition.yaml"))
    path = tmp_path / "debt_capacity.xlsx"
    path.write_bytes(workbook(report))
    html = recorder.workbook_card(path)
    assert html.count("<li>") == 6
    for value in (path.name, aud(report.debt), report.binding, aud(report.equity), ratio(report.min_dscr)):
        assert value in html


def test_caption_times(recorder: ModuleType) -> None:
    assert recorder.ass_time(0.12) == "0:00:00.12"
    assert recorder.ass_time(59.999) == "0:01:00.00"
    assert recorder.ass_time(73.067) == "0:01:13.07"


def test_intro_trim(recorder: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    # Ignore white startup frames and short grey flashes before the marker.
    pixels = bytes([255, 80, 255, 79, 80, 82, 234, 240])
    monkeypatch.setattr(recorder.subprocess, "check_output", lambda command: pixels)
    assert recorder.first_title_frame(Path("capture.webm")) == 6
    pixels = bytes([255, 80, 80, 255])
    with pytest.raises(RuntimeError, match="marker missing"):
        recorder.first_title_frame(Path("capture.webm"))
