---
description: Preflight check for the ADDER kit — Python, packages, Excel, DART key, SEC contact, connections, MCP, base-rate panel, version, write access, law lookup, permissions, optional keys, ADDER hook (18 items). Same as /준비점검.
argument-hint: "[--언어 ko]"
---

# /preflight — run once before first use, and whenever something fails

1. Run `python3 -X utf8 스크립트/준비점검.py --언어 en $ARGUMENTS` from the kit folder (inside the plugin folder if installed as a plugin). Show the table **verbatim**.
2. Ask only about the items under “Next”, **one at a time**, using the guidance text printed under the table.
3. Keys and contacts (⑥ `OPENDART_API_KEY` — only for Korean companies, ⑦ `SEC_CONTACT_EMAIL` — for US companies):
   - Ask the user to run `python3 -X utf8 스크립트/준비점검.py --저장 OPENDART_API_KEY` **in their own terminal** (input is hidden). Do not ask them to paste keys into the chat.
   - If they already pasted it, pass it **only through standard input** (never as a command argument) and **never repeat the value** — report the length only.
   - “Later” → run `--저장` with an empty value; it is recorded as deferred.
4. After saving: “open a new terminal and restart Claude so the MCP picks it up”.
5. If ② packages are missing, do not ask: run the three lines under ② (create the kit virtual environment `~/.dcf캐시/venv`, install the packages, rerun this check with that Python) in order, as they are. Never pip install into the system or Homebrew Python. From then on the ADDER hook makes `python3` · `python` and the hooks use that Python.
   Do not start a valuation while a required item (①②⑬⑱) is missing. If ⑱ ADDER hook is missing, show the guidance under the table as is and stop: only this hook writes the branch launch ledger, and without it the final compile stops. Without ⑦, overseas peers (SEC-filing comparable companies) are left out even for Korean companies: show the guidance under the table as is (it does not stop). ⑩ DART MCP is also needed for Korean companies — if missing it appears under next steps.
6. **If both ⑥ and ⑦ are missing (first start), a guide is printed above the table and the check exits with 1** — show `시작하기_인증키.md` from the kit folder (where to apply, which menus, approval time, limits) and let the user apply **themselves**. Never sign up or apply on their behalf. Optional keys (⑭ `LAW_OC`, ⑯ `ECOS_API_KEY`, ⑰ `KOSIS_API_KEY`) use the same `--저장`.

ADDER uses the DART MCP to look up filings (⑩ — needed for Korean companies). Numbers in the assumption source cells still come from the documents fetched by direct `dart_fetch.py` / `sec_fetch.py` calls, so every number keeps its source; do not copy values the MCP gave in chat into source cells.
