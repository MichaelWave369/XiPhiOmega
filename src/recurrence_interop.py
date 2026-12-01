"""Versioned bounded ASCII packets; no authority and no received code execution."""
import hashlib
from src.complete_state import canonical, validate, digest
from src.coupled_phase import clocks, coupled_period
from src.modular_traversal import position
from src.historical_replay import build, pin, checkpoint, resume, apply, HASH
from scripts.genesis_lab import strict_json

MAX_PACKET_BYTES = 8192
KINDS = ("position", "normalized_phase", "state_observation", "developmental_receipt",
         "checkpoint", "commitment_declaration")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def encode(kind, payload):
    raw = canonical(dict(schema="xpo-035-packet-v1", kind=kind, payload=payload)).encode("ascii")
    decode(raw, hashlib.sha256(raw).hexdigest())
    return raw


def decode(raw, retained_digest):
    require(type(raw) is bytes and 0 < len(raw) <= MAX_PACKET_BYTES, "packet byte bound")
    require(type(retained_digest) is str and HASH.fullmatch(retained_digest) is not None
            and hashlib.sha256(raw).hexdigest() == retained_digest, "retained packet commitment")
    packet = strict_json(raw)
    require(type(packet) is dict and set(packet) == {"schema", "kind", "payload"}
            and packet["schema"] == "xpo-035-packet-v1" and packet["kind"] in KINDS,
            "packet version/kind")
    require(raw == canonical(packet).encode("ascii"), "canonical packet bytes")
    kind, value = packet["kind"], packet["payload"]
    require(type(value) is dict, "typed payload")
    try:
        if kind == "position":
            expected = position(value["depth"], value["origin"], value["operator"], value["tick"])
            require(canonical(value) == canonical(expected), "position payload")
        elif kind == "normalized_phase":
            require(set(value) == {"tick", "normalized_phase"} and
                    canonical(value["normalized_phase"]) == canonical(clocks(value["tick"])), "phase payload")
        elif kind == "state_observation":
            validate(value)
        elif kind == "developmental_receipt":
            require(set(value) == {"config", "previous", "receipt"}, "event envelope")
            receipt = value["receipt"]
            expected = apply(value["config"], value["previous"], receipt["event"]["command"], receipt["event"]["index"])
            require(canonical(expected) == canonical(receipt), "event payload")
        elif kind == "checkpoint":
            require(set(value) == {"checkpoint", "suffix", "journal_pin", "checkpoint_pin"}, "checkpoint envelope")
            resume(value["checkpoint"], value["suffix"], value["journal_pin"], value["checkpoint_pin"])
        else:
            require(set(value) == {"journal_pin", "checkpoint_pin", "endpoint", "event_count"}
                    and type(value["event_count"]) is int and 0 <= value["event_count"] <= 64
                    and all(type(value[k]) is str and HASH.fullmatch(value[k]) is not None
                            for k in ("journal_pin", "checkpoint_pin", "endpoint")), "commitment declaration")
    except (KeyError, TypeError, AttributeError, RecursionError, OverflowError) as error:
        raise ValueError("malformed typed packet") from error
    return packet


def fixtures():
    config = dict(depth=4, origin="19", operator="37")
    delta = str(coupled_period(4, "37"))
    journal = build(config, [dict(kind="add", delta=delta, key="alpha", amount=3),
                             dict(kind="link", delta=delta, edge=["alpha", "gamma"]),
                             dict(kind="erase", delta=delta, key="beta")])
    retained = pin(journal)
    saved = checkpoint(journal, 1, retained)
    tick = str(10**200 + 369)
    payloads = (
        position(64, "19", "-73", tick),
        dict(tick=tick, normalized_phase=clocks(tick)),
        journal["records"][0]["after"],
        dict(config=config, previous=journal["initial"], receipt=journal["records"][0]),
        dict(checkpoint=saved, suffix=journal["records"][1:], journal_pin=retained, checkpoint_pin=digest(saved)),
        dict(journal_pin=retained, checkpoint_pin=digest(saved), endpoint=journal["endpoint"], event_count=3))
    return [encode(kind, value) for kind, value in zip(KINDS, payloads)]
