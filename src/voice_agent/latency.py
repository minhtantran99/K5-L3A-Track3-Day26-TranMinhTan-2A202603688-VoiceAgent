"""Đo latency tự động theo từng lượt hỏi-đáp (Bài nâng cao C)."""

from __future__ import annotations

import math
import time
from pathlib import Path

from pipecat.frames.frames import BotStartedSpeakingFrame, UserStoppedSpeakingFrame
from pipecat.observers.base_observer import BaseObserver, FramePushed

from .transcript import TranscriptLogger, read_transcript


class TurnLatencyObserver(BaseObserver):
    """Ghi nhận khoảng thời gian từ UserStoppedSpeakingFrame đến BotStartedSpeakingFrame."""

    def __init__(self, transcript: TranscriptLogger) -> None:
        super().__init__()
        self._transcript = transcript
        self._user_stopped_at: float | None = None
        self._last_user_frame_id: int | None = None
        self._last_bot_frame_id: int | None = None

    @staticmethod
    def _timestamp_secs(data: FramePushed) -> float:
        if getattr(data, "timestamp", 0):
            return data.timestamp / 1_000_000_000
        return time.monotonic()

    async def on_push_frame(self, data: FramePushed) -> None:
        frame = data.frame
        if isinstance(frame, UserStoppedSpeakingFrame):
            if frame.id == self._last_user_frame_id:
                return
            self._last_user_frame_id = frame.id
            self._user_stopped_at = self._timestamp_secs(data)
        elif isinstance(frame, BotStartedSpeakingFrame):
            if self._user_stopped_at is None or frame.id == self._last_bot_frame_id:
                return
            self._last_bot_frame_id = frame.id
            latency_s = max(0.0, self._timestamp_secs(data) - self._user_stopped_at)
            self._user_stopped_at = None
            self._transcript.write_latency(latency_s)


def extract_latencies(paths: list[Path]) -> list[float]:
    """Đọc danh sách file transcript JSONL và trích các giá trị latency_s."""
    values: list[float] = []
    for path in paths:
        for row in read_transcript(path):
            if row.get("event") == "latency" and isinstance(row.get("latency_s"), (int, float)):
                values.append(float(row["latency_s"]))
    return values


def summarize_latencies(latencies: list[float]) -> dict[str, float | int]:
    """Tính count, avg, p90, min, max cho danh sách latency (giây)."""
    if not latencies:
        raise ValueError("Chưa có dữ liệu latency")
    ordered = sorted(latencies)
    n = len(ordered)
    p90_idx = max(0, math.ceil(0.9 * n) - 1)
    return {
        "count": n,
        "avg_s": round(sum(ordered) / n, 3),
        "p90_s": round(ordered[p90_idx], 3),
        "min_s": round(ordered[0], 3),
        "max_s": round(ordered[-1], 3),
    }
