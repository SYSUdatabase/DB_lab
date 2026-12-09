"""Generate the Week 14 SQL candidates with an isolated Codex context per question."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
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


def codex_input(template: str, schema: str, question: str) -> str:
    return (
        "只使用下列材料作答。不要使用工具、读取文件或执行 SQL。\n\n"
        f"{template.strip()}\n\n{schema.strip()}\n\n{question.strip()}\n"
    )


def codex_question(folder: Path, model: str) -> bool:
    prompt = (folder / "input.txt").read_bytes()
    with TemporaryDirectory(prefix="tokenhub-week14-codex-") as temp:
        directory = Path(temp)
        response = directory / "response.json"
        shape = directory / "output-schema.json"
        write_json(
            shape,
            {
                "type": "object",
                "properties": {"sql": {"type": "string"}, "explanation": {"type": "string"}},
                "required": ["sql", "explanation"],
                "additionalProperties": False,
            },
        )
        try:
            result = subprocess.run(
                [
                    "codex.cmd" if os.name == "nt" else "codex",
                    "exec",
                    "--skip-git-repo-check",
                    "--ephemeral",
                    "--ignore-user-config",
                    "--sandbox",
                    "read-only",
                    "--model",
                    model,
                    "-c",
                    'model_reasoning_effort="low"',
                    "--color",
                    "never",
                    "--output-schema",
                    str(shape),
                    "--output-last-message",
                    str(response),
                    "-",
                ],
                cwd=directory,
                input=prompt,
                capture_output=True,
                timeout=150,
                check=False,
            )
            if response.exists():
                (folder / "response.json").write_bytes(response.read_bytes())
            if result.returncode:
                write_json(folder / "generation_error.json", {"exit_code": result.returncode})
                return False
        except (OSError, subprocess.TimeoutExpired) as exc:
            write_json(folder / "generation_error.json", {"error_type": type(exc).__name__})
            return False
    return archive_codex(folder)


def codex_round(run_id: str, round_number: int, model: str | None) -> Path:
    template = DOCS / ("prompt_v1.md" if round_number == 1 else "prompt_codex_v2.md")
    schema = DOCS / "schema_context.md"
    folder = artifact_root(run_id) / f"round{round_number}"
    metadata: dict[str, str] = {
        "provider": "Codex CLI" if model is not None else "Codex isolated generation context",
        "template_sha256": hashlib.sha256(template.read_bytes()).hexdigest(),
        "schema_sha256": hashlib.sha256(schema.read_bytes()).hexdigest(),
        "questions_sha256": hashlib.sha256((DOCS / "questions.json").read_bytes()).hexdigest(),
    }
    if model is not None:
        metadata.update(model=model, reasoning_effort="low")
    else:
        metadata["model_version"] = "not exposed"
    if round_number == 2:
        first_folder = folder.parent / "round1"
        if not (first_folder / "evaluation.json").is_file():
            raise ValueError("Finish the first round review and evaluation before round 2")
        first = json.loads((first_folder / "manifest.json").read_text(encoding="utf-8"))
        for name in (
            "provider",
            "model",
            "model_version",
            "reasoning_effort",
            "schema_sha256",
            "questions_sha256",
        ):
            if first.get(name) != metadata.get(name):
                raise ValueError(f"Round 2 changed {name}")
        if first["template_sha256"] == metadata["template_sha256"]:
            raise ValueError("Round 2 must use a revised prompt")
    template_text = template.read_text(encoding="utf-8")
    schema_text = schema.read_text(encoding="utf-8")
    items = questions()
    folder.mkdir(parents=True, exist_ok=False)
    write_json(folder / "manifest.json", metadata)
    for item in items:
        record = folder / item["id"]
        record.mkdir()
        prompt = codex_input(template_text, schema_text, item["question"])
        (record / "input.txt").write_bytes(prompt.encode())
    return folder


def archive_codex(record: Path) -> bool:
    try:
        sql, explanation = extract_sql((record / "response.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        write_json(record / "generation_error.json", {"error_type": type(exc).__name__})
        return False
    raw = record / "raw.sql"
    note = record / "explanation.json"
    sql_bytes = sql.encode()
    if raw.exists() and raw.read_bytes() != sql_bytes:
        raise FileExistsError(f"Response conflicts with archived SQL: {raw}")
    if note.exists() and json.loads(note.read_text(encoding="utf-8")) != explanation:
        raise FileExistsError(f"Response conflicts with archived explanation: {note}")
    if not raw.exists():
        with raw.open("xb") as output:
            output.write(sql_bytes)
    if not note.exists():
        with note.open("x", encoding="utf-8") as output:
            output.write(json.dumps(explanation, ensure_ascii=False) + "\n")
    return True


def generate_codex(run_id: str, round_number: int, model: str) -> int:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]{1,79}", model):
        raise ValueError("Invalid Codex model identifier")
    folder = codex_round(run_id, round_number, model)
    inputs = [folder / qid for qid in QUESTION_IDS]
    with ThreadPoolExecutor(max_workers=4) as pool:
        generated = sum(pool.map(lambda item: codex_question(item, model), inputs))
    print(f"Saved {generated}/{len(inputs)} Codex SQL responses to {folder}")
    return int(generated != len(inputs))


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
    operation = parser.add_mutually_exclusive_group()
    operation.add_argument("--codex-model", help="Generate with the named model via the Codex CLI")
    operation.add_argument(
        "--prepare-codex", action="store_true", help="Save isolated Codex inputs"
    )
    operation.add_argument(
        "--import-codex", action="store_true", help="Extract saved Codex responses"
    )
    args = parser.parse_args()
    try:
        if args.prepare_codex:
            print(codex_round(args.run_id, args.round, None))
            return 0
        if args.import_codex:
            folder = artifact_root(args.run_id) / f"round{args.round}"
            generated = sum(archive_codex(folder / qid) for qid in QUESTION_IDS)
            print(f"Saved {generated}/{len(QUESTION_IDS)} Codex SQL responses to {folder}")
            return int(generated != len(QUESTION_IDS))
        if args.codex_model:
            return generate_codex(args.run_id, args.round, args.codex_model)
        return generate(args.run_id, args.round)
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
