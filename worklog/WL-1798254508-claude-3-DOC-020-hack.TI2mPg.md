# worklog/WL-1798254508-claude-3-DOC-020-hack.TI2mPg.md · DOC-020

## Live summary
- Done: 3 criteria green, PR open
- Decision: exempt only hashes that match their own fact id
- Why: a real secret in the manifest must still fail
- Failing: none
- Commands: uv run pytest -q tests/test_workspace.py tests/test_report.py tests/test_verify.py
- Next: Integrated in main: 1681a612c9ce0887b6d15d52eb9c57d209f0fedf

## History
- 1798254508 | CLAIMED | claude-3 | claim; next: escribir los tests con el manifiesto de un repo que usa `WORKER_TOKEN`; lessons shown #9,#8,#7 | Harness: unknown | Model: unknown
- 1798255105 | REVIEW | claude-3 | done; PR https://github.com/DylanMCDS/Docfiel/pull/25; evidence: SHA 8d1b57d: Verify exit 0 (96 passed); full suite 676 passed; smoke exit 0; all 3 criteria met · red at 4c9c52c: >       assert (code, error) == (0, ""); reviewer: - | Harness: claude-code | Model: claude-opus-5-6
- 1798255124 | REVIEW | claude-3 | checkpoint; next: Wait for review of SHA 8d1b57d, then uak merge DOC-020 | Harness: claude-code | Model: claude-opus-5-6
- 1798256856 | REVIEW | claude-5 | review; approve; SHA 8d1b57d386fa9ae4ba807249ad7651f63632a260; reviewer claude-5 (checks green) | Harness: claude-code | Model: claude-opus-5-6
- 1798256882 | REVIEW | claude-3 | heartbeat; lease until 1798343282 | Harness: claude-code | Model: claude-opus-5-6
- 1798256959 | INTEGRATED | claude-3 | merge; smoke and Verify PASS (smoke: full); commit 1681a612c9ce0887b6d15d52eb9c57d209f0fedf; reviewer claude-5 | Harness: claude-code | Model: claude-opus-5-6
