"""Exercise the strict interface and validate the registered Action Request."""
import json
from pathlib import Path
import sys

from jsonschema import Draft202012Validator
from planner_interface import bind, parse

contract = Path(sys.argv[1])
output = Path(sys.argv[2])
schema = json.loads(contract.read_text())
validator = Draft202012Validator({**schema, "oneOf": [{"$ref": "#/$defs/ActionRequest"}]})
valid = '{"skill_id":"FORWARD_050","reason_summary":"観測","expected_effect":"前進を提案"}'
tests = [
    ("malformed_json", "{"),
    ("unknown_skill", valid.replace("FORWARD_050", "TURN_090")),
    ("extra_parameters", valid[:-1] + ',"parameters":{"distance_m":1}}'),
    ("missing_field", '{"skill_id":"WAIT","reason_summary":"観測"}'),
    ("empty_rationale", valid.replace("観測", " ")),
    ("duplicate_id", valid[:-1] + ',"skill_id":"WAIT"}'),
]
with output.open("x") as stream:
    def record(row):
        stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    for test, value in tests:
        try:
            parse(value)
        except ValueError as exc:
            record({"kind": "offline_parser_rejection", "test": test, "raw": value,
                    "decision": "REJECTED", "reason": str(exc), "dispatched": False})
        else:
            raise AssertionError(test)
    for skill in ("FORWARD_050", "WAIT", "TASK_COMPLETE"):
        decision = parse(valid.replace("FORWARD_050", skill))
        request = bind(decision["skill_id"], "l06-contract-unit:" + skill, validator)
        if skill == "FORWARD_050":
            assert request["profile"] == "simulation"
            assert request["target"] == {"distance_m": .5, "duration_s": None, "speed_mps": None}
        else:
            assert request is None
        record({"kind": "offline_binding", "skill": skill, "request": request, "dispatched": False})
