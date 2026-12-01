"""XPO-034 retained checkpoints and sparse replay, with explicit payload loss."""
import json
import re
from src.developmental_continuity import genesis, transition, MAX_EVENTS
from src.complete_state import observe, compare, validate, canonical, digest, label
from src.modular_traversal import position

SCHEMA = "xpo-034-journal-v1"
HASH = re.compile(r"[0-9a-f]{64}")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def detached(value):
    return json.loads(canonical(value))


def apply(config, previous, command, index):
    previous = validate(previous)
    require(type(index) is int and 1 <= index <= MAX_EVENTS, "event index")
    require(type(command) is dict, "command")
    traversal = previous["traversal"]["position"]
    require(type(config) is dict and set(config) == {"depth", "origin", "operator"}
            and all(traversal[k] == config[k] for k in config), "configuration binding")
    require(previous["content"]["evidence_lineage"]["count"] == str(index - 1), "lineage index")
    if command.get("kind") != "erase":
        return transition(config, previous, command, index)
    require(set(command) == {"kind", "delta", "key"} and label(command["key"])
            and command["key"] in previous["content"]["memory"], "erase command")
    # Reuse the existing time-advance validation. Only this new journal version
    # adds a non-injective memory operation; XPO-031's command set is unchanged.
    advanced = transition(config, previous, dict(kind="advance", delta=command["delta"]), index)
    event = dict(advanced["event"], command=detached(command))
    payload = previous["content"]
    memory = dict(payload["memory"])
    memory[command["key"]] = 0
    after = observe(**config, tick=event["tick"], memory=memory,
                    relations=payload["relationships"],
                    lineage=dict(count=str(index), tip=digest(event)))
    return dict(event=event, after=after)


def build(config, commands):
    require(type(commands) is list and len(commands) <= MAX_EVENTS, "event budget")
    initial = genesis(config)
    previous, records = initial, []
    for index, command in enumerate(commands, 1):
        receipt = apply(config, previous, command, index)
        records.append(receipt)
        previous = receipt["after"]
    return detached(dict(schema=SCHEMA, config=config, initial=initial, records=records,
                         endpoint=digest(previous), comparison=compare(initial, previous)))


def head_commitment(config, initial, count, endpoint):
    return digest(dict(schema="xpo-034-retained-head-v1", config_digest=digest(config),
                       initial=digest(initial), count=count, endpoint=endpoint))


def pin(journal):
    # The final observation commits recursively to previous observations/events.
    return head_commitment(journal["config"], journal["initial"],
                           len(journal["records"]), journal["endpoint"])


def verify(journal, retained_pin):
    require(type(journal) is dict and set(journal) ==
            {"schema", "config", "initial", "records", "endpoint", "comparison"}, "journal shape")
    require(type(journal["records"]) is list and len(journal["records"]) <= MAX_EVENTS, "event budget")
    try:
        require(type(retained_pin) is str and HASH.fullmatch(retained_pin) is not None
                and pin(journal) == retained_pin, "retained journal commitment")
        commands = [record["event"]["command"] for record in journal["records"]]
        expected = build(journal["config"], commands)
        require(canonical(expected) == canonical(journal), "history replay mismatch")
        return expected["records"][-1]["after"] if expected["records"] else expected["initial"]
    except (KeyError, TypeError, AttributeError, RecursionError, OverflowError) as error:
        raise ValueError("malformed history") from error


def checkpoint(journal, step, retained_pin):
    verify(journal, retained_pin)
    require(type(step) is int and 0 <= step <= len(journal["records"]), "checkpoint step")
    observation = journal["records"][step - 1]["after"] if step else journal["initial"]
    return detached(dict(schema="xpo-034-checkpoint-v1", config=journal["config"],
                         journal_pin=retained_pin, step=step, record_count=len(journal["records"]),
                         prefix_digest=digest(journal["records"][:step]), snapshot=observation,
                         snapshot_digest=digest(observation)))


def resume(saved, suffix, retained_journal_pin, retained_checkpoint_pin):
    require(type(saved) is dict and set(saved) ==
            {"schema", "config", "journal_pin", "step", "record_count", "prefix_digest", "snapshot", "snapshot_digest"},
            "checkpoint shape")
    require(type(suffix) is list and len(suffix) <= MAX_EVENTS, "suffix budget")
    try:
        require(saved["schema"] == "xpo-034-checkpoint-v1" and
                all(type(value) is str and HASH.fullmatch(value) is not None for value in
                    (retained_journal_pin, retained_checkpoint_pin, saved["prefix_digest"])), "checkpoint commitment shape")
        require(type(saved["step"]) is int and type(saved["record_count"]) is int and
                0 <= saved["step"] <= saved["record_count"] <= MAX_EVENTS and
                len(suffix) == saved["record_count"] - saved["step"], "suffix completeness")
        require(digest(saved) == retained_checkpoint_pin and saved["journal_pin"] == retained_journal_pin,
                "retained checkpoint commitment")
        previous = validate(saved["snapshot"])
        require(digest(previous) == saved["snapshot_digest"] and
                previous["content"]["evidence_lineage"]["count"] == str(saved["step"]), "checkpoint snapshot")
        initial = genesis(saved["config"])
        if saved["step"] == 0:
            require(canonical(previous) == canonical(initial), "genesis checkpoint")
        for index, record in enumerate(suffix, saved["step"] + 1):
            expected = apply(saved["config"], previous, record["event"]["command"], index)
            require(canonical(expected) == canonical(record), "suffix event mismatch")
            previous = expected["after"]
        require(head_commitment(saved["config"], initial, saved["record_count"], digest(previous)) ==
                retained_journal_pin, "retained endpoint mismatch")
        return detached(previous)
    except (KeyError, TypeError, AttributeError, RecursionError, OverflowError) as error:
        raise ValueError("malformed checkpoint/suffix") from error


def inverse_address(observation):
    record = validate(observation)["traversal"]["position"]
    inverse = position(record["depth"], record["address"], str(-int(record["operator"])), record["tick"])
    return dict(schema="xpo-034-address-inverse-v1", source=record, inverse=inverse,
                restored_origin=inverse["address"] == record["origin"])


def reverse_bits(value):
    require(type(value) is str and 1 <= len(value) <= 256 and set(value) <= {"0", "1"}, "bounded bit value")
    return value[::-1]
