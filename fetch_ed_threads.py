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
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


BASE_URL = "https://us.edstem.org/api"
DEFAULT_TOKEN_FILE = Path(__file__).with_name("ed_api_token.txt")
DEFAULT_GPU_COURSE_NAME = "GPU HW"
KNOWN_COURSE_NAMES = {
    "98643": "GPU HW and SW",
}
CACHE_SIGNATURE_FIELDS = (
    "accepted_id",
    "approved_status",
    "category",
    "content",
    "document",
    "is_answered",
    "is_archived",
    "is_endorsed",
    "is_locked",
    "is_pinned",
    "is_private",
    "is_staff_answered",
    "is_student_answered",
    "reply_count",
    "subcategory",
    "subsubcategory",
    "title",
    "type",
    "unresolved_count",
    "vote_count",
)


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


def find_course_name(courses: list[dict[str, Any]], selected: Any) -> str | None:
    for course in courses:
        if str(course_id(course)) == str(selected):
            return course_name(course)
    return KNOWN_COURSE_NAMES.get(str(selected))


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


def fetch_thread_detail(token: str, thread_id: Any) -> dict[str, Any]:
    payload = request_json(f"/threads/{thread_id}", token)
    if not isinstance(payload, dict):
        raise EdApiError(f"Thread {thread_id} detail response was not an object.")
    thread = payload.get("thread")
    if not isinstance(thread, dict):
        raise EdApiError(f"Thread {thread_id} detail response did not include thread.")
    return payload


def thread_id(item: dict[str, Any]) -> Any:
    return item.get("id") or item.get("thread_id")


def cache_signature_fields(include_updated_at: bool = False) -> tuple[str, ...]:
    if include_updated_at:
        return CACHE_SIGNATURE_FIELDS + ("updated_at",)
    return CACHE_SIGNATURE_FIELDS


def thread_cache_signature(
    item: dict[str, Any],
    include_updated_at: bool = False,
) -> dict[str, Any]:
    fields = cache_signature_fields(include_updated_at)
    return {field: item.get(field) for field in fields}


def cached_thread_details(output_dir: Path, course: Any) -> dict[str, dict[str, Any]]:
    try:
        archive_path = latest_archive_path(output_dir, course)
        payload = json.loads(archive_path.read_text(encoding="utf-8"))
    except (EdApiError, json.JSONDecodeError):
        return {}

    cached: dict[str, dict[str, Any]] = {}
    for detail in payload.get("thread_details") or []:
        if not isinstance(detail, dict):
            continue
        thread = detail.get("thread")
        if not isinstance(thread, dict):
            continue
        cached_id = thread_id(thread)
        if cached_id is not None:
            cached[str(cached_id)] = detail
    return cached


def can_reuse_thread_detail(
    summary: dict[str, Any],
    cached_detail: dict[str, Any] | None,
    strict_updated_at: bool = False,
) -> bool:
    if not cached_detail:
        return False
    cached_thread = cached_detail.get("thread")
    if not isinstance(cached_thread, dict):
        return False
    return thread_cache_signature(summary, strict_updated_at) == thread_cache_signature(
        cached_thread,
        strict_updated_at,
    )


def fetch_course_archive(
    token: str,
    course: Any,
    name: str | None,
    limit: int | None,
    delay_seconds: float,
    output_dir: Path,
    use_cache: bool,
    strict_updated_at: bool,
) -> dict[str, Any]:
    summaries = fetch_threads(token, course, limit)
    threads = iter_thread_items(summaries)
    cached = cached_thread_details(output_dir, course) if use_cache else {}
    cache_source = str(latest_archive_path(output_dir, course)) if use_cache and cached else None
    cache_hits = 0
    cache_misses = 0
    archive: dict[str, Any] = {
        "course_id": course,
        "course_name": name or KNOWN_COURSE_NAMES.get(str(course)) or str(course),
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "cache": {
            "enabled": use_cache,
            "hits": 0,
            "misses": 0,
            "source": cache_source,
            "signature_fields": list(cache_signature_fields(strict_updated_at)),
            "strict_updated_at": strict_updated_at,
        },
        "summary": summaries,
        "thread_details": [],
    }

    for index, thread in enumerate(threads, start=1):
        current_thread_id = thread_id(thread)
        if current_thread_id is None:
            continue
        cached_detail = cached.get(str(current_thread_id))
        if can_reuse_thread_detail(thread, cached_detail, strict_updated_at):
            cache_hits += 1
            print(f"Using cached thread {index}/{len(threads)}: {current_thread_id}", file=sys.stderr)
            archive["thread_details"].append(cached_detail)
            continue

        cache_misses += 1
        print(f"Fetching thread {index}/{len(threads)}: {current_thread_id}", file=sys.stderr)
        archive["thread_details"].append(fetch_thread_detail(token, current_thread_id))
        if delay_seconds and index < len(threads):
            time.sleep(delay_seconds)

    archive["cache"]["hits"] = cache_hits
    archive["cache"]["misses"] = cache_misses
    return archive


def write_json(output_dir: Path, course: Any, payload: Any, label: str = "threads") -> Path:
    data_dir = output_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = data_dir / f"course_{course}_{label}_{timestamp}.json"
    path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    return path


def write_latest_json(output_dir: Path, course: Any, payload: Any, label: str) -> Path:
    data_dir = output_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    path = data_dir / f"course_{course}_{label}_latest.json"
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


def iter_archive_threads(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, dict) and isinstance(payload.get("thread_details"), list):
        threads: list[dict[str, Any]] = []
        for detail in payload["thread_details"]:
            if isinstance(detail, dict) and isinstance(detail.get("thread"), dict):
                threads.append(detail["thread"])
        return threads
    return iter_thread_items(payload)


def collect_users(payload: Any) -> dict[Any, str]:
    users: dict[Any, str] = {}

    def add_user(user: Any) -> None:
        if isinstance(user, dict) and user.get("id") is not None and user.get("name"):
            users[user["id"]] = str(user["name"])

    if isinstance(payload, dict):
        for user in payload.get("users") or []:
            add_user(user)
        summary = payload.get("summary")
        if isinstance(summary, dict):
            for user in summary.get("users") or []:
                add_user(user)
        for detail in payload.get("thread_details") or []:
            if isinstance(detail, dict):
                for user in detail.get("users") or []:
                    add_user(user)
                thread = detail.get("thread")
                if isinstance(thread, dict):
                    add_user(thread.get("user"))
    else:
        for item in iter_thread_items(payload):
            add_user(item.get("user"))

    return users


def text_from_html(value: Any) -> str:
    if value is None:
        return ""
    text = str(value)
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"</p\s*>", "\n\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(text).strip()


def display_user(item: dict[str, Any], users: dict[Any, str] | None = None) -> str:
    user = item.get("user")
    if isinstance(user, dict) and user.get("name"):
        return str(user["name"])
    user_id = item.get("user_id")
    if users and user_id in users:
        return users[user_id]
    return f"user {user_id}" if user_id else "unknown user"


def body_text(item: dict[str, Any]) -> str:
    body = (
        item.get("document")
        or item.get("content")
        or item.get("body")
        or item.get("text")
        or ""
    )
    return textwrap.dedent(text_from_html(body)).strip()


def slugify(value: Any, fallback: str) -> str:
    text = str(value or fallback).lower()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text[:80] or fallback


def thread_filename(item: dict[str, Any]) -> str:
    thread_id = item.get("id") or item.get("thread_id") or "unknown"
    number = item.get("number")
    title_slug = slugify(item.get("title"), "thread")
    if number:
        return f"{int(number):04d}-{title_slug}-{thread_id}.md"
    return f"{title_slug}-{thread_id}.md"


def course_display_name(course: Any, payload: Any | None = None) -> str:
    if isinstance(payload, dict) and payload.get("course_name"):
        return str(payload["course_name"])
    return KNOWN_COURSE_NAMES.get(str(course)) or f"Course {course}"


def course_path_slug(course: Any, payload: Any | None = None) -> str:
    return slugify(course_display_name(course, payload), f"course-{course}")


def append_reply_sections(
    sections: list[str],
    item: dict[str, Any],
    heading: str,
    users: dict[Any, str],
    depth: int = 3,
) -> None:
    marker = "#" * min(depth, 6)
    item_id = item.get("id") or ""
    created_at = item.get("created_at") or item.get("created") or ""
    sections.append(f"{marker} {heading} {item_id}".rstrip() + "\n")
    sections.append(f"- author: {display_user(item, users)}\n- created: {created_at}\n")
    text = body_text(item)
    if text:
        sections.append("\n" + text + "\n")

    for child in item.get("comments") or []:
        if isinstance(child, dict):
            append_reply_sections(sections, child, "Comment", users, depth + 1)


def format_index_entry(entry: dict[str, Any]) -> str:
    return (
        f"- [{entry['title']}]({entry['link']})"
        f" | author: {entry['author']}"
        f" | likes: {entry['likes']}"
        f" | pinned: {entry['pinned']}"
        f" | replies: {entry['replies']}\n"
    )


def render_markdown(output_dir: Path, course: Any, payload: Any) -> Path:
    threads_dir = output_dir / "threads"
    slug = course_path_slug(course, payload)
    course_dir = threads_dir / slug
    threads_dir.mkdir(parents=True, exist_ok=True)
    course_dir.mkdir(parents=True, exist_ok=True)
    index_path = threads_dir / f"{slug}_threads.md"

    index_sections = [f"# Ed Discussion Threads for {course_display_name(course, payload)}\n"]
    users = collect_users(payload)
    index_entries: list[dict[str, Any]] = []
    for item in iter_archive_threads(payload):
        title = item.get("title") or item.get("name") or f"Thread {item.get('id', '')}".strip()
        thread_id = item.get("id") or item.get("thread_id") or ""
        number = item.get("number") or ""
        created_at = item.get("created_at") or item.get("created") or ""
        category = item.get("category", "")
        subcategory = item.get("subcategory", "")
        pinned = bool(item.get("is_pinned"))
        likes = item.get("vote_count", 0)
        filename = thread_filename(item)
        relative_link = f"{slug}/{filename}"

        index_entries.append(
            {
                "title": title,
                "link": relative_link,
                "author": display_user(item, users),
                "category": category or "Uncategorized",
                "likes": likes,
                "pinned": pinned,
                "replies": item.get("reply_count", 0),
            }
        )

        sections = [f"# {title}\n"]
        sections.append(
            f"- id: {thread_id}\n"
            f"- number: {number}\n"
            f"- author: {display_user(item, users)}\n"
            f"- category: {category}\n"
            f"- subcategory: {subcategory}\n"
            f"- likes: {likes}\n"
            f"- pinned: {pinned}\n"
            f"- created: {created_at}\n"
            f"- updated: {item.get('updated_at', '')}\n"
            f"- replies: {item.get('reply_count', 0)}\n"
            f"- type: {item.get('type', '')}\n"
        )
        cleaned_body = body_text(item)
        if cleaned_body:
            sections.append("\n" + cleaned_body + "\n")

        for answer in item.get("answers") or []:
            if isinstance(answer, dict):
                append_reply_sections(sections, answer, "Answer", users)
        for comment in item.get("comments") or []:
            if isinstance(comment, dict):
                append_reply_sections(sections, comment, "Comment", users)

        (course_dir / filename).write_text("\n".join(sections), encoding="utf-8")

    pinned_entries = [entry for entry in index_entries if entry["pinned"]]
    if pinned_entries:
        index_sections.append("## Pinned Threads\n")
        for entry in pinned_entries:
            index_sections.append(format_index_entry(entry))

    categories = sorted({entry["category"] for entry in index_entries})
    for category in categories:
        index_sections.append(f"## {category}\n")
        for entry in index_entries:
            if entry["category"] == category:
                index_sections.append(format_index_entry(entry))

    index_path.write_text("\n".join(index_sections), encoding="utf-8")
    return index_path


def latest_archive_path(output_dir: Path, course: Any | None) -> Path:
    data_dir = output_dir / "data"
    if course:
        preferred = data_dir / f"course_{course}_archive_latest.json"
        if preferred.exists():
            return preferred
        matches = sorted(data_dir.glob(f"course_{course}_archive_*.json"))
    else:
        matches = sorted(data_dir.glob("course_*_archive_latest.json"))
        if not matches:
            matches = sorted(data_dir.glob("course_*_archive_*.json"))
    if not matches:
        raise EdApiError("No local archive found. Run --fetch-all first.")
    return matches[-1]


def search_markdown(output_dir: Path, course: Any | None, query: str) -> int:
    if course:
        try:
            payload = json.loads(latest_archive_path(output_dir, course).read_text(encoding="utf-8"))
        except EdApiError:
            payload = None
        slug = course_path_slug(course, payload)
        paths = sorted((output_dir / "threads" / slug).glob("*.md"))
        index_path = output_dir / "threads" / f"{slug}_threads.md"
        if index_path.exists():
            paths.insert(0, index_path)

        if not paths:
            paths = sorted((output_dir / "threads" / f"course_{course}").glob("*.md"))
            legacy_index = output_dir / "threads" / f"course_{course}_threads.md"
            if legacy_index.exists():
                paths.insert(0, legacy_index)
    else:
        paths = sorted((output_dir / "threads").glob("course_*_threads.md"))
        paths.extend(sorted((output_dir / "threads").glob("course_*/*.md")))
        if not paths:
            raise EdApiError("No rendered Markdown found. Run --fetch-all first.")

    if not paths:
        raise EdApiError("No rendered Markdown found. Run --fetch-all first.")

    pattern = re.compile(re.escape(query), re.IGNORECASE)
    matches = 0
    for path in paths:
        lines = path.read_text(encoding="utf-8").splitlines()
        current_thread = ""
        for line_number, line in enumerate(lines, start=1):
            if line.startswith("# "):
                current_thread = line[2:]
            if pattern.search(line):
                matches += 1
                print(f"{path}:{line_number}: {current_thread}: {line}")
    return matches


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
    parser.add_argument("--fetch-all", action="store_true", help="Fetch every thread detail for the selected course.")
    parser.add_argument(
        "--use-cache",
        action="store_true",
        help="Reuse unchanged thread details from the latest local archive when fetching all threads.",
    )
    parser.add_argument(
        "--force-refresh",
        action="store_true",
        help="Fetch every thread detail even if --use-cache is also provided.",
    )
    parser.add_argument(
        "--cache-strict-updated-at",
        action="store_true",
        help=(
            "Treat thread updated_at changes as cache misses. By default updated_at "
            "is ignored because Ed changes it for non-content activity."
        ),
    )
    parser.add_argument("--delay", type=float, default=0.1, help="Seconds to pause between thread detail requests.")
    parser.add_argument("--search", help="Search the local rendered Markdown archive; does not call Ed.")
    parser.add_argument("--render-from-latest", action="store_true", help="Regenerate Markdown from the latest local archive.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    try:
        if args.search:
            matches = search_markdown(args.output_dir, args.course_id, args.search)
            if matches == 0:
                print("No matches.")
            return 0

        if args.render_from_latest:
            archive_path = latest_archive_path(args.output_dir, args.course_id)
            payload = json.loads(archive_path.read_text(encoding="utf-8"))
            selected = args.course_id or payload.get("course_id") or "unknown"
            markdown_path = render_markdown(args.output_dir, selected, payload)
            print(f"Wrote Markdown: {markdown_path}")
            return 0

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

        selected = select_course(
            courses,
            args.course_id,
            args.course_name or (DEFAULT_GPU_COURSE_NAME if args.fetch_all else None),
        )
        selected_name = find_course_name(courses, selected)
        if args.fetch_all:
            payload = fetch_course_archive(
                token,
                selected,
                selected_name,
                args.limit or 1000,
                args.delay,
                args.output_dir,
                args.use_cache and not args.force_refresh,
                args.cache_strict_updated_at,
            )
            json_path = write_json(args.output_dir, selected, payload, "archive")
            latest_path = write_latest_json(args.output_dir, selected, payload, "archive")
            print(f"Wrote archive JSON: {json_path}")
            print(f"Wrote latest archive JSON: {latest_path}")
            markdown_path = render_markdown(args.output_dir, selected, payload)
            print(f"Wrote Markdown: {markdown_path}")
            return 0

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
