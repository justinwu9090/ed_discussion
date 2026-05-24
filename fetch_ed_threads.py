#!/usr/bin/env python3
"""Read-only Ed Discussion thread fetcher."""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import textwrap
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


BASE_URL = "https://us.edstem.org/api"
DEFAULT_TOKEN_FILE = Path(__file__).with_name("ed_api_token.txt")


class EdApiError(RuntimeError):
    pass


def load_token(token_file: Path) -> str:
    token = os.environ.get("ED_API_TOKEN")
    if token:
        return token.strip()

    try:
        return token_file.read_text(encoding="utf-8").strip()
    except FileNotFoundError as exc:
        raise EdApiError(
            f"Token not found. Set ED_API_TOKEN or create {token_file}."
        ) from exc


def request_json(path: str, token: str, params: dict[str, Any] | None = None) -> Any:
    url = f"{BASE_URL}{path}"
    if params:
        clean_params = {k: v for k, v in params.items() if v is not None}
        if clean_params:
            url = f"{url}?{urlencode(clean_params)}"

    request = Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
            "User-Agent": "local-ed-discussion-fetcher/1.0",
        },
        method="GET",
    )

    try:
        with urlopen(request, timeout=30) as response:
            body = response.read().decode("utf-8")
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise EdApiError(f"Ed API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise EdApiError(f"Could not reach Ed API: {exc.reason}") from exc

    try:
        return json.loads(body)
    except json.JSONDecodeError as exc:
        raise EdApiError("Ed API returned non-JSON data.") from exc


def find_courses(user_payload: Any) -> list[dict[str, Any]]:
    if not isinstance(user_payload, dict):
        return []

    candidates: list[Any] = []
    for key in ("courses", "course", "enrollments"):
        value = user_payload.get(key)
        if isinstance(value, list):
            candidates.extend(value)

    user = user_payload.get("user")
    if isinstance(user, dict):
        for key in ("courses", "course", "enrollments"):
            value = user.get(key)
            if isinstance(value, list):
                candidates.extend(value)

    courses: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in candidates:
        course = item.get("course") if isinstance(item, dict) else None
        if not isinstance(course, dict) and isinstance(item, dict):
            course = item
        if not isinstance(course, dict):
            continue

        course_id = course.get("id") or course.get("course_id")
        name = course.get("name") or course.get("title") or course.get("code")
        key = str(course_id or name)
        if key in seen:
            continue
        seen.add(key)
        courses.append(course)

    return courses


def course_id(course: dict[str, Any]) -> Any:
    return course.get("id") or course.get("course_id")


def course_name(course: dict[str, Any]) -> str:
    for key in ("name", "title", "code"):
        value = course.get(key)
        if value:
            return str(value)
    return "(unnamed course)"


def select_course(
    courses: list[dict[str, Any]],
    requested_id: str | None,
    requested_name: str | None,
) -> Any:
    if requested_id:
        return requested_id

    if not requested_name:
        raise EdApiError("Provide --course-id or --course-name, or use --list-courses.")

    matches = [
        course
        for course in courses
        if requested_name.lower() in course_name(course).lower()
    ]
    if not matches:
        raise EdApiError(f"No enrolled course matched {requested_name!r}.")
    if len(matches) > 1:
        formatted = "\n".join(
            f"- {course_id(course)}: {course_name(course)}" for course in matches
        )
        raise EdApiError(f"Multiple courses matched {requested_name!r}:\n{formatted}")

    selected_id = course_id(matches[0])
    if selected_id is None:
        raise EdApiError(f"Matched course has no id: {course_name(matches[0])}")
    return selected_id


def fetch_threads(token: str, course: Any, limit: int | None) -> Any:
    params = {"course_id": course, "limit": limit}
    failures: list[str] = []

    for path in ("/threads", "/courses/{course_id}/threads"):
        resolved = path.format(course_id=course)
        try:
            return request_json(resolved, token, params if "{course_id}" not in path else {"limit": limit})
        except EdApiError as exc:
            failures.append(f"{resolved}: {exc}")

    raise EdApiError("Could not fetch threads from known endpoints:\n" + "\n".join(failures))


def write_json(output_dir: Path, course: Any, payload: Any) -> Path:
    data_dir = output_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = data_dir / f"course_{course}_threads_{timestamp}.json"
    path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    return path


def iter_thread_items(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if not isinstance(payload, dict):
        return []
    for key in ("threads", "posts", "items", "data"):
        value = payload.get(key)
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]
    return []


def text_from_html(value: Any) -> str:
    if value is None:
        return ""
    text = str(value)
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"</p\s*>", "\n\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(text).strip()


def render_markdown(output_dir: Path, course: Any, payload: Any) -> Path:
    threads_dir = output_dir / "threads"
    threads_dir.mkdir(parents=True, exist_ok=True)
    path = threads_dir / f"course_{course}_threads.md"

    sections = [f"# Ed Discussion Threads for Course {course}\n"]
    for item in iter_thread_items(payload):
        title = item.get("title") or item.get("name") or f"Thread {item.get('id', '')}".strip()
        thread_id = item.get("id") or item.get("thread_id") or ""
        created_at = item.get("created_at") or item.get("created") or ""
        body = (
            item.get("document")
            or item.get("content")
            or item.get("body")
            or item.get("text")
            or ""
        )
        sections.append(f"## {title}\n")
        if thread_id or created_at:
            sections.append(f"- id: {thread_id}\n- created: {created_at}\n")
        cleaned_body = text_from_html(body)
        if cleaned_body:
            sections.append("\n" + textwrap.dedent(cleaned_body).strip() + "\n")

    path.write_text("\n".join(sections), encoding="utf-8")
    return path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch Ed Discussion course threads with read-only GET requests."
    )
    parser.add_argument("--list-courses", action="store_true", help="List enrolled courses and exit.")
    parser.add_argument("--course-id", help="Ed course id to fetch.")
    parser.add_argument("--course-name", help="Substring used to select one enrolled course.")
    parser.add_argument("--limit", type=int, help="Maximum number of threads to request.")
    parser.add_argument("--output-dir", type=Path, default=Path("."), help="Directory for data/ and threads/.")
    parser.add_argument("--token-file", type=Path, default=DEFAULT_TOKEN_FILE, help=argparse.SUPPRESS)
    parser.add_argument("--render-markdown", action="store_true", help="Also render a searchable Markdown file.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    try:
        token = load_token(args.token_file)
        user_payload = request_json("/user", token)
        courses = find_courses(user_payload)

        if args.list_courses:
            if not courses:
                print("No courses found in /api/user response.")
                return 0
            for course in courses:
                print(f"{course_id(course)}\t{course_name(course)}")
            return 0

        selected = select_course(courses, args.course_id, args.course_name)
        payload = fetch_threads(token, selected, args.limit)
        json_path = write_json(args.output_dir, selected, payload)
        print(f"Wrote raw JSON: {json_path}")

        if args.render_markdown:
            markdown_path = render_markdown(args.output_dir, selected, payload)
            print(f"Wrote Markdown: {markdown_path}")

        return 0
    except EdApiError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
