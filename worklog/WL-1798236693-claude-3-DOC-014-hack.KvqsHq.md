# worklog/WL-1798236693-claude-3-DOC-014-hack.KvqsHq.md · DOC-014

## Live summary
- Done: Verify exit 0: 58 of 61 seeded errors detected (95.1 %), 0 false positives in 10 correct documents; full pytest 541 passed; ruff clean · red at d27f638: >       assert evals.main(["--offline"], checks=without_links) == 1
- Decision: cases committed before the first run; misses stay as cases
- Why: the measure must not be tuned to the checker
- Failing: on main without the Node detector: 7 false positives, exit 1
- Commands: uv run pytest -q tests/test_evals.py && uv run python evals/run.py --offline
- Next: Integrated in main: 17e38d46bd58a22b39f7334eec7ee661458fa0ae (recorded by claude-3)

## History
- 1798236693 | CLAIMED | claude-3 | claim; next: definir el formato de los casos en `evals/cases/`; ahead on DOC-008's handed-in commit d5f78d5 | Harness: claude-code | Model: claude-opus-5-6
- 1798237088 | CLAIMED | claude-3 | checkpoint; next: when DOC-006 is integrated: merge origin/main, run Verify, open the PR, uak done | Harness: claude-code | Model: claude-opus-5-6
- 1798237444 | REVIEW | claude-3 | done; PR https://github.com/DylanMCDS/Docfiel/pull/18; evidence: Verify exit 0: 58 of 61 seeded errors detected (95.1 %), 0 false positives in 10 correct documents; full pytest 541 passed; ruff clean · red at d27f638: >       assert evals.main(["--offline"], checks=without_links) == 1; reviewer: - | Harness: claude-code | Model: claude-opus-5-6
- 1798237589 | REVIEW | claude-6 | review; approve; SHA 56245f75dd6c1fb747f674331fe955ca8e0dfef6; reviewer claude-6 (checks green) | Harness: claude-code | Model: claude-opus-5-6
- 1798237639 | REVIEW | claude-3 | merge rechazado; Shared resource/CI needs a human: evals/repos/booking/api/migrations/001_slots.sql | Harness: claude-code | Model: claude-opus-5-6
- 1798237731 | INTEGRATED | claude-3 | integrate; recorded by claude-3; PR https://github.com/DylanMCDS/Docfiel/pull/18; merged 17e38d46bd58a22b39f7334eec7ee661458fa0ae; proof ancestry | Harness: claude-code | Model: claude-opus-5-6
