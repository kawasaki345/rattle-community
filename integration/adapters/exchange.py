"""Read local v1 exchange files. Print JSON without running a checker or editing inputs."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import stat
import sys

from jsonschema import Draft202012Validator
from referencing import Registry, Resource


def _validators():
    directory = Path(__file__).resolve().parents[1] / "schemas"
    schemas = {}
    registry = Registry()
    for name in ("diagnostic", "task", "result"):
        path = directory / f"{name.upper()}_SCHEMA.json"
        schema = json.loads(path.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        registry = registry.with_resource(schema["$id"], Resource.from_contents(schema))
        schemas[name] = schema
    return {k: Draft202012Validator(s, registry=registry) for k, s in schemas.items()}


SCHEMAS = _validators()
_SENSITIVE = re.compile(
    r"password|passwd|secret|token|authorization|bearer|api[ -]?key|private[ -]?key|"
    r"credential|github[ -]?pat|\bgh[pousr]-|\bsk-|akia[A-Z0-9]{16}|[a-z0-9]{33,}", re.I
)
_DECLARATIONS = re.compile(
    r"\b(?:axioms?|sorry|unsafe|admit|unproved|from|use|mod|pub|where|data|record|abbrev)\b"
)


def _file(path):
    # Operator-selected paths only. Check each component in a stable workspace.
    for entry in (*reversed(path.absolute().parents), path.absolute()):
        info = entry.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("linked input")
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("expected regular file")
    with path.open("rb") as f:
        data = f.read(65537)
    if len(data) > 65536:
        raise ValueError("oversized input")
    return data


def _object(items):
    result = dict(items)
    if len(items) != len(result):
        raise ValueError("duplicate key")
    return result


def _number(text):
    value = float(text)
    if not math.isfinite(value):
        raise ValueError("invalid number")
    return value


def _read(path):
    obj = json.loads(_file(path).decode("utf-8"), object_pairs_hook=_object,
                     parse_constant=_number, parse_float=_number)
    if not isinstance(obj, dict):
        raise ValueError("expected object")
    return obj


def _policy(obj):
    for key, value in obj.items():
        if isinstance(value, dict):
            _policy(value)
        elif isinstance(value, str):
            if not value.isprintable():
                raise ValueError("control character")
            # Pins and hashes already have fixed, narrow schema constraints.
            if key in ("goal", "context", "task_id", "project_id", "family", "candidate_proof"):
                if _SENSITIVE.search(value):
                    raise ValueError("sensitive text")
        elif isinstance(value, float) and (key != "cost_usd" or not math.isfinite(value)):
            raise ValueError("invalid number")


def _expression(text):
    if _DECLARATIONS.search(text) or not re.search("[a-zA-Z]", text):
        raise ValueError("unsupported expression")
    depth = 0
    for char in text:
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth < 0:
                raise ValueError("unexpected close")
    if depth or re.search(r"\( *\)", text):
        raise ValueError("invalid parentheses")


def validate(kind, obj):
    if not SCHEMAS[kind].is_valid(obj):
        raise ValueError("invalid schema")
    _policy(obj)
    if kind == "result":
        _expression(obj["candidate_proof"])


def read_task(path):
    task = _read(path)
    validate("task", task)
    template = _file(path.parent / "project" / "src" / "Lib.antt")
    region = task["allowed_edit_region"]
    if hashlib.sha256(template).hexdigest() != region["template_sha256"]:
        raise ValueError("template changed")
    source = template.decode("utf-8")
    if source.count("{{PROOF}}") != 1 or not re.search(
        r"^[a-zA-Z][A-Za-z0-9 ]*= *\{\{PROOF\}\} *\r?$", source, re.MULTILINE
    ):
        raise ValueError("expected one marker on a simple clause")
    return task


def _manifest(task):
    revision = "/".join(task[k] for k in (
        "version", "source_commit", "toolchain_version", "compiler_version", "antt_version"
    ))
    return {
        "task": {"id": task["task_id"], "project": task["project_id"],
                 "family": task["family"], "revision": revision,
                 "goal": task["goal"], "context": task["context"]},
        "checker": {"kind": "antt", "root": "project", "file": "src/Lib.antt",
                    "target": "src", "timeout": 300},
    }


def export(path):
    return _manifest(read_task(path))


def _request_digest(task):
    # The native manifest alone omits the diagnostic and the template digest.
    encoded = json.dumps(task, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def request(task_path):
    task = read_task(task_path)
    return {"version": "paired-v1", "request_sha256": _request_digest(task),
            "manifest": _manifest(task)}


def _result(task, proof):
    result = dict(version="v1", task=task, candidate_proof=proof,
                  validation_result="unverified", execution_time_ms=None,
                  tokens=None, cost_usd=None)
    validate("result", result)
    return result


def wrap(path, proposal):
    task = read_task(path)
    reply = _read(proposal)
    if reply.keys() != {"proof"}:
        raise ValueError("expected proof only")
    return _result(task, reply["proof"])


def receive(task_path, reply_path):
    task = read_task(task_path)
    reply = _read(reply_path)
    if reply.keys() != {"version", "request_sha256", "proof"} or reply["version"] != "paired-v1":
        raise ValueError("expected paired reply")
    if reply["request_sha256"] != _request_digest(task):
        raise ValueError("request mismatch")
    return _result(task, reply["proof"])


def review(path, result):
    task = read_task(path)
    response = _read(result)
    validate("result", response)
    if task != response["task"]:
        raise ValueError("task mismatch")
    return response


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    for function in (export, wrap, review, request, receive):
        command = commands.add_parser(function.__name__)
        command.set_defaults(run=function)
        command.add_argument("task", type=Path)
        if function not in (export, request):
            command.add_argument("reply", type=Path)
    args = parser.parse_args(argv)
    try:
        output = args.run(args.task, args.reply) if hasattr(args, "reply") else args.run(args.task)
    except (OSError, ValueError, RecursionError, OverflowError):
        print('{"error": "exchange rejected"}', file=sys.stderr)
        return 2
    print(json.dumps(output, allow_nan=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
