"""A small, self-contained event pipeline used as the system under test.

It is an ORIGINAL, simplified illustration of a typical security-event
pre-processing flow (decompress -> parse -> filter -> map -> tag -> enrich).
It contains no code or data from any employer.
"""
import base64
import json
import zlib
from dataclasses import dataclass, field
from datetime import datetime, timezone

SEVERITY_MAP = {"low": 1, "medium": 2, "high": 3, "critical": 4}
REQUIRED_FIELDS = ("timestamp", "host", "event_type", "severity")


class UnsupportedEncodingError(ValueError):
    """Payload encoding is not supported; the message is dropped."""


class AssetNotFoundError(LookupError):
    """Host is unknown; the event is routed to the dead-letter queue (DLQ)."""


def decompress(payload: str, encoding: str = "none") -> bytes:
    if encoding == "none":
        return payload.encode("utf-8")
    if encoding == "base64":
        return base64.b64decode(payload)
    if encoding == "zlib+base64":
        return zlib.decompress(base64.b64decode(payload))
    raise UnsupportedEncodingError(f"unsupported encoding: {encoding}")


def parse(raw: bytes) -> dict:
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("event must be a JSON object")
    return data


def to_epoch_ms(iso_ts: str) -> int:
    """Convert an ISO-8601 timestamp (Z or +hh:mm offset) to epoch milliseconds."""
    dt = datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return int(dt.timestamp() * 1000)


def passes_filter(event: dict, min_severity: str = "low") -> bool:
    sev = SEVERITY_MAP.get(str(event.get("severity", "")).lower())
    if sev is None:
        return True  # invalid severity is rejected later by mapping (goes to DLQ, not silently dropped)
    return sev >= SEVERITY_MAP[min_severity]


def map_to_ocsf(event: dict) -> dict:
    missing = [f for f in REQUIRED_FIELDS if f not in event]
    if missing:
        raise ValueError(f"missing fields: {missing}")
    severity_id = SEVERITY_MAP.get(str(event["severity"]).lower())
    if severity_id is None:
        raise ValueError(f"unknown severity: {event['severity']}")
    return {
        "time": to_epoch_ms(event["timestamp"]),
        "severity_id": severity_id,
        "type_name": event["event_type"],
        "device": {"hostname": event["host"]},
        "metadata": {"version": "1.0.0"},
        "tags": [],
    }


def add_tags(event: dict) -> dict:
    prefix = event["type_name"].split("_")[0]
    event["tags"] = [f"edr_{prefix}"]
    if event["severity_id"] >= SEVERITY_MAP["high"]:
        event["tags"].append("priority")
    return event


def enrich_asset(event: dict, asset_db: dict) -> dict:
    host = event["device"]["hostname"]
    if host not in asset_db:
        raise AssetNotFoundError(host)
    event["device"].update(asset_db[host])
    return event


@dataclass
class PipelineResult:
    ready: list = field(default_factory=list)    # delivered downstream
    dlq: list = field(default_factory=list)      # invalid or unknown asset
    dropped: list = field(default_factory=list)  # unsupported encoding or filtered out


class EventPipeline:
    def __init__(self, asset_db: dict, min_severity: str = "low"):
        self.asset_db = asset_db
        self.min_severity = min_severity

    def process(self, messages: list) -> PipelineResult:
        result = PipelineResult()
        for msg in messages:
            try:
                raw = decompress(msg["payload"], msg.get("encoding", "none"))
                event = parse(raw)
                if not passes_filter(event, self.min_severity):
                    result.dropped.append({"msg": msg, "reason": "filtered"})
                    continue
                event = enrich_asset(add_tags(map_to_ocsf(event)), self.asset_db)
                result.ready.append(event)
            except UnsupportedEncodingError as exc:
                result.dropped.append({"msg": msg, "reason": str(exc)})
            except AssetNotFoundError as exc:
                result.dlq.append({"msg": msg, "reason": f"unknown asset: {exc}"})
            except (ValueError, KeyError) as exc:  # bad JSON, missing fields, bad base64
                result.dlq.append({"msg": msg, "reason": f"invalid event: {exc}"})
        return result
