# STATE

Phase: execution
Updated: 1798237766
AVAILABLE: DOC-015 
CLAIMED: DOC-013 DOC-018 
BLOCKED: -
REVIEW: DOC-016 DOC-017 
INTEGRATED: DOC-001 DOC-002 DOC-003 DOC-004 DOC-005 DOC-006 DOC-007 DOC-008 DOC-009 DOC-010 DOC-011 DOC-012 DOC-014 
CANCELLED: -

Claims (first 24; status --task ID shows detail):
DOC-013 | CLAIMED | claude-1 | until 1798251811
DOC-016 | REVIEW | claude-2 | until 1798323947
DOC-017 | REVIEW | claude-2 | until 1798323887
DOC-018 | CLAIMED | claude-4 | until 1798252166

Blockers: BLOCKED tasks; use status --task ID --summary.
Current decisions (last 5):
- 1798236512 | DOC-009 | record after Claude writes a document with markers; write replaces sections and refuses those edited by hand | Why: handwritten text is never lost
- 1798236680 | DOC-006 | scope-aware names; unproven values are not_detected | Why: a guess reported as detected would mislead the verifier
- 1798237088 | DOC-014 | cases committed before the first run; misses stay as cases | Why: the measure must not be tuned to the checker
- 1798237296 | DOC-016 | handwritten text changes only on an exists/error finding, in its own commit | Why: spec rule approved in PR 12
- 1798237487 | DOC-017 | requirements notes under docs/ stay silent | Why: an integrated test asserts it

Global next step: available P0; else review PRs, tests, demo, rehearsal.
Why: bounded snapshot to resume without rereading history.
