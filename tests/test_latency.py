from __future__ import annotations

from types import SimpleNamespace

import pytest
from pipecat.frames.frames import BotStartedSpeakingFrame, UserStoppedSpeakingFrame

from voice_agent.cli import main
from voice_agent.latency import TurnLatencyObserver, extract_latencies, summarize_latencies
from voice_agent.transcript import TranscriptLogger, read_transcript


async def test_turn_latency_observer_records_turn_and_deduplicates(tmp_path):
    transcript = TranscriptLogger("lat01", log_dir=tmp_path)
    observer = TurnLatencyObserver(transcript)

    # Greeting trước khi user nói không được tính là một lượt đo latency.
    greeting = BotStartedSpeakingFrame()
    await observer.on_push_frame(SimpleNamespace(frame=greeting, timestamp=1_000_000_000))
    assert not transcript.path.exists()

    user_stop = UserStoppedSpeakingFrame()
    # Frame đi qua nhiều processor (cùng id) -> giữ nguyên mốc đầu tiên.
    await observer.on_push_frame(SimpleNamespace(frame=user_stop, timestamp=2_000_000_000))
    await observer.on_push_frame(SimpleNamespace(frame=user_stop, timestamp=2_500_000_000))

    bot_start = BotStartedSpeakingFrame()
    await observer.on_push_frame(SimpleNamespace(frame=bot_start, timestamp=3_450_000_000))
    await observer.on_push_frame(SimpleNamespace(frame=bot_start, timestamp=3_900_000_000))

    rows = read_transcript(transcript.path)
    assert len(rows) == 1
    assert rows[0]["role"] == "metric"
    assert rows[0]["event"] == "latency"
    assert rows[0]["latency_s"] == 1.45


def test_summarize_latencies_computes_avg_and_p90():
    stats = summarize_latencies([0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0])
    assert stats["count"] == 10
    assert stats["avg_s"] == 2.75
    assert stats["p90_s"] == 4.5
    assert stats["min_s"] == 0.5
    assert stats["max_s"] == 5.0


def test_summarize_latencies_rejects_empty():
    with pytest.raises(ValueError, match="Chưa có dữ liệu"):
        summarize_latencies([])


def test_cli_latency_reads_transcripts(tmp_path, capsys):
    log = TranscriptLogger("lat02", log_dir=tmp_path)
    log.write("user", "xin chào")
    log.write_latency(1.2)
    log.write_latency(1.8)
    assert extract_latencies([log.path]) == [1.2, 1.8]

    code = main(["latency", str(tmp_path / "transcript-*.jsonl")])
    out = capsys.readouterr().out
    assert code == 0
    assert "Số lượt: 2" in out
    assert "Trung bình: 1.500s" in out
    assert "p90: 1.800s" in out
