"""Generate a fixed Week 14 question set through a Chat Completions endpoint."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import TypedDict, cast
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs/week14"
QUESTION_IDS = tuple(f"Q{index:02}" for index in range(1, 15))


class Question(TypedDict):
    id: str
    question: str
    ordered: bool


def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def questions() -> list[Question]:
    data = cast(list[Question], json.loads((DOCS / "questions.json").read_text(encoding="utf-8")))
    if tuple(item["id"] for item in data) != QUESTION_IDS:
        raise ValueError("Expected ordered questions Q01 through Q14")
    return data


def artifact_root(run_id: str) -> Path:
    if not re.fullmatch(r"WebW14[A-Za-z0-9]{1,9}", run_id):
        raise ValueError("Expected a Week 14 RunId")
    return ROOT / "result/week14" / run_id


def extract_sql(content: str) -> tuple[str, str]:
    value = json.loads(content)
    sql, explanation = value["sql"], value["explanation"]
    if not isinstance(sql, str) or not isinstance(explanation, str) or not sql.strip():
        raise ValueError("Response must include SQL and explanation strings")
    return sql, explanation


def request_sql(endpoint: str, key: str, body: dict[str, object]) -> bytes:
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    request = Request(endpoint, data=json.dumps(body).encode(), headers=headers, method="POST")
    with urlopen(request, timeout=45) as response:
        result = response.read(1_048_577)
    if len(result) > 1_048_576:
        raise ValueError("Response exceeds 1 MiB")
    return result


def generate(run_id: str, round_number: int) -> int:
    endpoint = os.environ.get("DB_LAB_WEEK14_ENDPOINT", "")
    model = os.environ.get("DB_LAB_WEEK14_MODEL", "")
    key = os.environ.get("DB_LAB_WEEK14_API_KEY", "")
    target = urlparse(endpoint)
    local = target.hostname in {"localhost", "127.0.0.1", "::1"}
    if (
        not model
        or not target.hostname
        or target.username
        or target.query
        or target.fragment
        or not (target.scheme == "https" or (local and target.scheme == "http"))
        or (not local and not key)
    ):
        raise ValueError("Set DB_LAB_WEEK14_ENDPOINT, DB_LAB_WEEK14_MODEL and provider API key")
    items = questions()
    version = (DOCS / f"prompt_v{round_number}.md").read_bytes()
    schema = (DOCS / "schema_context.md").read_bytes()
    folder = artifact_root(run_id) / f"round{round_number}"
    metadata = {
        "model": model,
        "provider_host": target.hostname,
        "temperature": 0,
        "template_sha256": hashlib.sha256(version).hexdigest(),
        "schema_sha256": hashlib.sha256(schema).hexdigest(),
        "questions_sha256": hashlib.sha256((DOCS / "questions.json").read_bytes()).hexdigest(),
    }
    if round_number == 2:
        first = json.loads((folder.parent / "round1/manifest.json").read_text(encoding="utf-8"))
        for name in ("provider_host", "model", "temperature", "schema_sha256", "questions_sha256"):
            if first[name] != metadata[name]:
                raise ValueError(f"Round 2 changed {name}")
        if first["template_sha256"] == metadata["template_sha256"]:
            raise ValueError("Round 2 must use a revised prompt")
    folder.mkdir(parents=True, exist_ok=False)
    write_json(folder / "manifest.json", metadata)
    failures = 0
    for item in items:
        question_folder = folder / item["id"]
        question_folder.mkdir()
        payload = {
            "model": model,
            "temperature": 0,
            "messages": [
                {"role": "system", "content": version.decode() + "\n\n" + schema.decode()},
                {"role": "user", "content": item["question"]},
            ],
        }
        try:
            body = request_sql(endpoint, key, payload)
            (question_folder / "response.json").write_bytes(body)
            content = json.loads(body)["choices"][0]["message"]["content"]
            sql, explanation = extract_sql(content)
            (question_folder / "raw.sql").write_bytes(sql.encode())
            write_json(question_folder / "explanation.json", explanation)
        except (
            HTTPError,
            URLError,
            TimeoutError,
            ValueError,
            TypeError,
            KeyError,
            IndexError,
        ) as exc:
            failures += 1
            failure = {"error_type": type(exc).__name__}
            if isinstance(exc, HTTPError):
                failure["http_status"] = str(exc.code)
            write_json(question_folder / "generation_error.json", failure)
    print(f"Saved {len(items) - failures}/{len(items)} SQL responses to {folder}")
    return int(failures > 0)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--round", type=int, choices=(1, 2), required=True)
    args = parser.parse_args()
    try:
        return generate(args.run_id, args.round)
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
