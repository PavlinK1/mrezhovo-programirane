from __future__ import annotations

import json
import mimetypes
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from typing import Any
from urllib.parse import urlparse
from uuid import uuid4

HOST = "127.0.0.1"
PORT = 8000

ROOT_DIR = Path(__file__).resolve().parent
STATIC_DIR = ROOT_DIR / "static"
DATA_DIR = ROOT_DIR / "data"
DATA_FILE = DATA_DIR / "submissions.json"

PRIORITIES = {"low", "medium", "high"}
TOPICS = {"general", "bug", "feature", "support", "other"}
storage_lock = Lock()


def ensure_storage() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not DATA_FILE.exists():
        DATA_FILE.write_text('{"submissions": []}\n', encoding="utf-8")


def load_submissions() -> list[dict[str, Any]]:
    ensure_storage()
    with storage_lock:
        try:
            raw = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return []

    submissions = raw.get("submissions", []) if isinstance(raw, dict) else []
    if not isinstance(submissions, list):
        return []
    return [item for item in submissions if isinstance(item, dict)]


def save_submissions(items: list[dict[str, Any]]) -> None:
    ensure_storage()
    payload = {"submissions": items}
    with storage_lock:
        DATA_FILE.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )


def summarize_topics(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    counts: dict[str, int] = {}
    for item in items:
        topic = str(item.get("topic", "other"))
        counts[topic] = counts.get(topic, 0) + 1

    summary = [{"topic": key, "count": value} for key, value in counts.items()]
    summary.sort(key=lambda entry: entry["count"], reverse=True)
    return summary


def build_stats(items: list[dict[str, Any]]) -> dict[str, Any]:
    pending = sum(1 for item in items if item.get("status") == "pending")
    return {
        "total": len(items),
        "pending": pending,
        "resolved": len(items) - pending,
        "by_topic": summarize_topics(items),
    }


def parse_submission(payload: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
    errors: list[str] = []

    name = str(payload.get("name", "")).strip()
    email = str(payload.get("email", "")).strip()
    topic = str(payload.get("topic", "general")).strip().lower()
    priority = str(payload.get("priority", "medium")).strip().lower()
    message = str(payload.get("message", "")).strip()

    if len(name) < 2:
        errors.append("Name must be at least 2 characters.")
    if "@" not in email or "." not in email.split("@")[-1]:
        errors.append("Email is invalid.")
    if topic not in TOPICS:
        errors.append(f"Topic must be one of: {', '.join(sorted(TOPICS))}.")
    if priority not in PRIORITIES:
        errors.append(f"Priority must be one of: {', '.join(sorted(PRIORITIES))}.")
    if len(message) < 8:
        errors.append("Message must be at least 8 characters.")

    if errors:
        return None, errors

    submission = {
        "id": uuid4().hex[:10],
        "name": name,
        "email": email,
        "topic": topic,
        "priority": priority,
        "message": message,
        "status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    return submission, []


def is_inside_directory(path: Path, root: Path) -> bool:
    resolved_path = path.resolve()
    resolved_root = root.resolve()
    return resolved_path == resolved_root or resolved_root in resolved_path.parents


class AppHandler(BaseHTTPRequestHandler):
    server_version = "NetworkCourseWebApp/1.0"

    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/":
            self.serve_static_file(STATIC_DIR / "index.html")
            return
        if path == "/api/submissions":
            self.handle_get_submissions()
            return
        if path.startswith("/static/"):
            relative = path.removeprefix("/static/")
            self.serve_static_file(STATIC_DIR / relative)
            return
        self.send_json(HTTPStatus.NOT_FOUND, {"status": "error", "message": "Route not found."})

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/submissions":
            self.handle_create_submission()
            return
        self.send_json(HTTPStatus.NOT_FOUND, {"status": "error", "message": "Route not found."})

    def do_DELETE(self) -> None:
        path = urlparse(self.path).path
        if path.startswith("/api/submissions/"):
            submission_id = path.removeprefix("/api/submissions/").strip()
            if not submission_id:
                self.send_json(HTTPStatus.BAD_REQUEST, {"status": "error", "message": "Missing submission id."})
                return
            self.handle_delete_submission(submission_id)
            return
        self.send_json(HTTPStatus.NOT_FOUND, {"status": "error", "message": "Route not found."})

    def handle_get_submissions(self) -> None:
        submissions = load_submissions()
        submissions = list(reversed(submissions))
        self.send_json(
            HTTPStatus.OK,
            {
                "status": "ok",
                "submissions": submissions,
                "stats": build_stats(submissions),
            },
        )

    def handle_create_submission(self) -> None:
        payload, error = self.read_json_body()
        if error:
            self.send_json(HTTPStatus.BAD_REQUEST, {"status": "error", "message": error})
            return

        assert payload is not None
        submission, errors = parse_submission(payload)
        if errors:
            self.send_json(HTTPStatus.BAD_REQUEST, {"status": "error", "errors": errors})
            return

        assert submission is not None
        items = load_submissions()
        items.append(submission)
        save_submissions(items)
        latest = list(reversed(items))

        self.send_json(
            HTTPStatus.CREATED,
            {
                "status": "created",
                "submission": submission,
                "stats": build_stats(latest),
            },
        )

    def handle_delete_submission(self, submission_id: str) -> None:
        items = load_submissions()
        remaining = [item for item in items if str(item.get("id", "")) != submission_id]

        if len(remaining) == len(items):
            self.send_json(
                HTTPStatus.NOT_FOUND,
                {"status": "error", "message": f"Submission '{submission_id}' was not found."},
            )
            return

        save_submissions(remaining)
        latest = list(reversed(remaining))
        self.send_json(
            HTTPStatus.OK,
            {
                "status": "deleted",
                "id": submission_id,
                "stats": build_stats(latest),
            },
        )

    def read_json_body(self) -> tuple[dict[str, Any] | None, str | None]:
        length_header = self.headers.get("Content-Length", "").strip()
        if not length_header.isdigit():
            return None, "Missing or invalid Content-Length."

        content_length = int(length_header)
        if content_length <= 0:
            return None, "Request body is empty."

        raw = self.rfile.read(content_length)
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return None, "Body must be valid JSON in UTF-8."

        if not isinstance(payload, dict):
            return None, "JSON body must be an object."
        return payload, None

    def serve_static_file(self, file_path: Path) -> None:
        if not is_inside_directory(file_path, STATIC_DIR):
            self.send_json(HTTPStatus.FORBIDDEN, {"status": "error", "message": "Forbidden path."})
            return
        if not file_path.exists() or not file_path.is_file():
            self.send_json(HTTPStatus.NOT_FOUND, {"status": "error", "message": "File not found."})
            return

        content_type, _ = mimetypes.guess_type(str(file_path))
        mime = content_type or "application/octet-stream"
        content = file_path.read_bytes()

        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", f"{mime}; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def send_json(self, status: HTTPStatus, payload: dict[str, Any]) -> None:
        body = (json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt: str, *args: Any) -> None:
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] {self.client_address[0]} - {fmt % args}")


def run_server(host: str = HOST, port: int = PORT) -> None:
    ensure_storage()
    with ThreadingHTTPServer((host, port), AppHandler) as server:
        print(f"Web app running on http://{host}:{port}")
        print("Press Ctrl+C to stop.")
        server.serve_forever()


if __name__ == "__main__":
    run_server()
