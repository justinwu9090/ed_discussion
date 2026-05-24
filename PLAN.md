# Ed Discussion Fetcher Plan

Goal: build a small read-only local tool for accessing GPU HW Ed Discussion threads using the copied API token.

Current state:
- Token copied to `/home/jwu811/ed_discussion/ed_api_token.txt`.
- Codex config updated so after restart `/home/jwu811/ed_discussion` and `/home/jwu811/scripts` are writable roots.
- Do not embed or print the token. Load it from the token file at runtime.
- Do not touch `/home/jwu811/scripts` unless explicitly requested.

Implementation plan:
1. Work in `/home/jwu811/ed_discussion`.
2. Create a read-only Python script, likely `fetch_ed_threads.py`.
3. Script should load token from `ed_api_token.txt` or `ED_API_TOKEN`.
4. Call `https://us.edstem.org/api/user` with `Authorization: Bearer <token>`.
5. List enrolled courses and identify the GPU HW course ID by matching course names.
6. Fetch course threads from Ed API using the course ID.
7. Save raw JSON under `data/`.
8. Optionally render threads to Markdown under `threads/` for local search with `rg`.
9. Add basic CLI options:
   - `--list-courses`
   - `--course-id <id>`
   - `--course-name <substring>`
   - `--limit <n>`
   - `--output-dir <dir>`
10. Keep behavior read-only against Ed: GET requests only.

First command after restart:
```bash
cd /home/jwu811/ed_discussion
ls -la
```

Useful API pattern:
```bash
TOKEN="$(tr -d '\r\n' < ed_api_token.txt)"
curl -s -H "Authorization: Bearer $TOKEN" https://us.edstem.org/api/user
```

Notes:
- If API calls return 401, the token likely expired or is not the right Ed API token.
- If `jq` is available, use it for quick inspection; the Python script should not require it.
