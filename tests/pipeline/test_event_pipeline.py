import base64
import json
import time
import zlib

import pytest

from framework.event_pipeline import (
    UnsupportedEncodingError,
    decompress,
    passes_filter,
    to_epoch_ms,
)

pytestmark = pytest.mark.pipeline


def make_event(**overrides):
    event = {
        "timestamp": "2026-01-01T00:00:00Z",
        "host": "host-01",
        "event_type": "process_start",
        "severity": "medium",
    }
    event.update(overrides)
    return event


def encode(event, encoding="none"):
    raw = json.dumps(event).encode()
    if encoding == "base64":
        return {"payload": base64.b64encode(raw).decode(), "encoding": "base64"}
    if encoding == "zlib+base64":
        return {"payload": base64.b64encode(zlib.compress(raw)).decode(), "encoding": "zlib+base64"}
    return {"payload": raw.decode(), "encoding": encoding}


# ---- Decompressor ---------------------------------------------------------
@pytest.mark.parametrize("encoding", ["none", "base64", "zlib+base64"])
def test_all_supported_encodings_reach_ready(pipeline, encoding):
    result = pipeline.process([encode(make_event(), encoding)])
    assert len(result.ready) == 1
    assert not result.dlq and not result.dropped


def test_unsupported_encoding_is_dropped(pipeline):
    result = pipeline.process([{"payload": "x", "encoding": "rot13"}])
    assert len(result.dropped) == 1 and not result.ready
    assert "unsupported" in result.dropped[0]["reason"]


def test_decompress_raises_for_unknown_encoding():
    with pytest.raises(UnsupportedEncodingError):
        decompress("x", "gzip")


# ---- Parser and mapping ---------------------------------------------------
def test_invalid_json_goes_to_dlq(pipeline):
    result = pipeline.process([{"payload": "{not json", "encoding": "none"}])
    assert len(result.dlq) == 1 and not result.ready


@pytest.mark.parametrize("missing", ["timestamp", "host", "event_type", "severity"])
def test_missing_required_field_goes_to_dlq(pipeline, missing):
    event = make_event()
    del event[missing]
    result = pipeline.process([encode(event)])
    assert len(result.dlq) == 1
    assert missing in result.dlq[0]["reason"]


def test_unknown_severity_goes_to_dlq(pipeline):
    result = pipeline.process([encode(make_event(severity="catastrophic"))])
    assert len(result.dlq) == 1


@pytest.mark.parametrize(
    "iso, expected_ms",
    [
        ("1970-01-01T00:00:00Z", 0),
        ("1970-01-01T00:00:01Z", 1000),
        ("1970-01-01T05:30:00+05:30", 0),   # offset is honoured
        ("1970-01-01T00:00:00", 0),         # naive timestamp is treated as UTC
    ],
)
def test_timestamp_to_epoch_ms(iso, expected_ms):
    assert to_epoch_ms(iso) == expected_ms


def test_ocsf_mapping_fields(pipeline):
    event = pipeline.process([encode(make_event(severity="high"))]).ready[0]
    assert event["severity_id"] == 3
    assert event["type_name"] == "process_start"
    assert event["device"]["hostname"] == "host-01"
    assert event["metadata"]["version"] == "1.0.0"
    assert event["time"] == 1767225600000


# ---- Filter (boundary values) --------------------------------------------
@pytest.mark.parametrize(
    "severity, min_severity, expected",
    [
        ("low", "medium", False),      # just below the boundary
        ("medium", "medium", True),    # on the boundary
        ("high", "medium", True),      # above the boundary
        ("critical", "critical", True),
        ("high", "critical", False),
    ],
)
def test_severity_filter_boundaries(severity, min_severity, expected):
    assert passes_filter({"severity": severity}, min_severity) is expected


def test_filtered_events_are_dropped(asset_db):
    from framework.event_pipeline import EventPipeline

    pipe = EventPipeline(asset_db, min_severity="high")
    result = pipe.process([encode(make_event(severity="low")), encode(make_event(severity="high"))])
    assert len(result.ready) == 1
    assert len(result.dropped) == 1 and result.dropped[0]["reason"] == "filtered"


# ---- Tagging and enrichment ----------------------------------------------
def test_tags_follow_event_type_and_severity(pipeline):
    high = pipeline.process([encode(make_event(severity="critical"))]).ready[0]
    low = pipeline.process([encode(make_event(severity="low"))]).ready[0]
    assert high["tags"] == ["edr_process", "priority"]
    assert low["tags"] == ["edr_process"]


def test_known_asset_is_enriched(pipeline):
    device = pipeline.process([encode(make_event(host="host-02"))]).ready[0]["device"]
    assert device["owner"] == "bob" and device["ip"] == "10.0.0.2"


def test_unknown_asset_is_routed_to_dlq(pipeline):
    result = pipeline.process([encode(make_event(host="ghost-host"))])
    assert not result.ready
    assert "unknown asset" in result.dlq[0]["reason"]


# ---- Batch behaviour and performance sanity ------------------------------
def test_mixed_batch_is_routed_correctly(pipeline):
    batch = [
        encode(make_event(), "zlib+base64"),            # ready
        encode(make_event(host="ghost")),               # dlq
        {"payload": "x", "encoding": "rot13"},          # dropped
        {"payload": "{bad", "encoding": "none"},        # dlq
    ]
    result = pipeline.process(batch)
    assert (len(result.ready), len(result.dlq), len(result.dropped)) == (1, 2, 1)


def test_large_batch_is_processed_quickly_and_completely(pipeline):
    batch = [encode(make_event(host="host-01"), "zlib+base64") for _ in range(10_000)]
    start = time.perf_counter()
    result = pipeline.process(batch)
    elapsed = time.perf_counter() - start
    assert len(result.ready) == 10_000
    assert elapsed < 10, f"10k events took {elapsed:.1f}s"
