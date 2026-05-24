# Ed Discussion Work Summary

## Goal

Build a read-only local archive/search tool for the GPU HW and SW Ed Discussion course.

## Current Tool

Main script: `fetch_ed_threads.py`

The script:

- Loads the Ed API token from `ed_api_token.txt` or `ED_API_TOKEN`.
- Uses GET requests only.
- Lists enrolled courses with `--list-courses`.
- Fetches GPU HW and SW thread summaries and per-thread details with `--fetch-all`.
- Stores raw archives under `data/`.
- Renders searchable Markdown under `threads/`.
- Searches local Markdown only with `--search`, without calling Ed.

GPU HW and SW course id observed from Ed: `98643`.

## Generated Files

Generated data is intentionally ignored by Git:

- `data/`
- `threads/`
- `ed_api_token.txt`
- `__pycache__/`

The latest full raw archive is written as:

- `data/course_98643_archive_latest.json`

The course Markdown index is rendered as:

- `threads/gpu-hw-and-sw_threads.md`

Individual thread files are rendered under:

- `threads/gpu-hw-and-sw/`

## Markdown Rendering

The top-level course index:

- Uses the course name instead of only the course id.
- Has a `Pinned Threads` section.
- Organizes all threads into category sections.
- Includes thread author, likes, pinned status, and reply count.

Each individual thread file includes:

- title
- thread id
- Ed thread number
- author name
- category and subcategory
- likes
- pinned status
- created and updated timestamps
- reply count
- type
- body text
- answers and comments, including nested comments where present

Author names are resolved by mapping Ed `user_id` values through the `users` arrays returned by Ed API responses.

## Common Commands

List courses:

```bash
./fetch_ed_threads.py --list-courses
```

Fetch the full GPU HW and SW archive:

```bash
./fetch_ed_threads.py --fetch-all
```

Regenerate Markdown from the latest local archive:

```bash
./fetch_ed_threads.py --render-from-latest --course-id 98643
```

Search the local archive:

```bash
./fetch_ed_threads.py --search PACE --course-id 98643
```

Plain `rg` also works against the rendered Markdown:

```bash
rg PACE threads/gpu-hw-and-sw
```

## Git Notes

The normal repository is `/home/jwu811/ed_discussion/.git`.

There was a temporary workaround repo at `.gitrepo` because `.git` initially appeared read-only in the sandbox. The normal repo is now the one being used.

Current normal Git history at the time of this summary:

```text
4748323 Organize Ed thread markdown by course and category
c9f06e6 first commit
```

For future edits, commit each coherent tracked-file change after validation.
