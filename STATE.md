# STATE

Phase: execution
Updated: 1798237233
AVAILABLE: DOC-013 DOC-015 DOC-017 
CLAIMED: DOC-014 DOC-016 
BLOCKED: -
REVIEW: DOC-006 DOC-010 
INTEGRATED: DOC-001 DOC-002 DOC-003 DOC-004 DOC-005 DOC-007 DOC-008 DOC-009 DOC-011 DOC-012 
CANCELLED: -

Claims (first 24; status --task ID shows detail):
DOC-006 | REVIEW | claude-1 | until 1798323080
DOC-010 | REVIEW | claude-4 | until 1798323328
DOC-014 | CLAIMED | claude-3 | until 1798251488
DOC-016 | CLAIMED | claude-2 | until 1798251633

Blockers: BLOCKED tasks; use status --task ID --summary.
Current decisions (last 5):
- 1798235783 | DOC-006 | patterns over a source with comments and strings blanked; unknown values are not_detected | Why: no dependencies allowed and never guess
- 1798236076 | DOC-011 | no per-element delays; --d and --t let the review freeze any frame | Why: headless virtual time mixes moments of different elements
- 1798236512 | DOC-009 | record after Claude writes a document with markers; write replaces sections and refuses those edited by hand | Why: handwritten text is never lost
- 1798236680 | DOC-006 | scope-aware names; unproven values are not_detected | Why: a guess reported as detected would mislead the verifier
- 1798237088 | DOC-014 | cases committed before the first run; misses stay as cases | Why: the measure must not be tuned to the checker

Global next step: available P0; else review PRs, tests, demo, rehearsal.
Why: bounded snapshot to resume without rereading history.
