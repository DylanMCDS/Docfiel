# DECISIONS

Coordination decisions on the claims branch.
Why: a reversible option after 15 min keeps work moving.
- 1798234362 | DOC-001 | run.py COMMAND loads docfiel/COMMAND.py main(argv)->int; registry discovers modules by file | Why: later tasks plug in without editing shared files
- 1798234389 | DOC-012 | handwritten contradicted text is only proposed in the report | Why: spec and DOC-009 keep text outside markers
- 1798234439 | DOC-003 | Dylan has not chosen yet; DECISION.md not written on purpose | Why: the criterion requires a human choice
- 1798234586 | DOC-002 | not_detected facts keep file and line with value null; fact id and hash leave the line out; closed kind list; only severity error gives exit 1 | Why: seven tasks build on this in parallel and must agree
- 1798234994 | DOC-004 | one JSON document with facts and findings; secret files and omissions are findings, check=secrets lists what DOC-010 must remove | Why: reuses the contract, no new format
- 1798235033 | DOC-003 | Dylan picked D with the project's 3D model; final look awaits his approval | Why: auto-merge is on and the look feeds DOC-011
- 1798235287 | DOC-003 | direction D with the blocky avatar | Why: Dylan's choice
- 1798235545 | DOC-005 | what needs run time (computed prefixes, Django methods) is not_detected | Why: a guess would reach the docs as fact
- 1798235783 | DOC-006 | patterns over a source with comments and strings blanked; unknown values are not_detected | Why: no dependencies allowed and never guess
- 1798236076 | DOC-011 | no per-element delays; --d and --t let the review freeze any frame | Why: headless virtual time mixes moments of different elements
- 1798236512 | DOC-009 | record after Claude writes a document with markers; write replaces sections and refuses those edited by hand | Why: handwritten text is never lost
- 1798236680 | DOC-006 | scope-aware names; unproven values are not_detected | Why: a guess reported as detected would mislead the verifier
- 1798237088 | DOC-014 | cases committed before the first run; misses stay as cases | Why: the measure must not be tuned to the checker
- 1798237296 | DOC-016 | handwritten text changes only on an exists/error finding, in its own commit | Why: spec rule approved in PR 12
- 1798237487 | DOC-017 | requirements notes under docs/ stay silent | Why: an integrated test asserts it
- 1798238148 | DOC-013 | verify restores hidden files only while it checks; the counter of corrections lives in a file | Why: claims reads the disk; the limit must not depend on the model
- 1798239188 | DOC-015 | Run on clones with claude -p and --plugin-dir, stream-json for audit | Why: The person's repositories stay untouched and usage is measured
- 1798239199 | DOC-015 | Run on clones with claude -p and --plugin-dir, stream-json for audit | Why: The person's repositories stay untouched and usage is measured
- 1798254310 | DOC-015 | Regenerate the 3 README after DOC-019 and DOC-020 | Why: Dylan asked for a sober style that follows each repo's tone; the manifest bug hit 2 of 3 repos
- 1798254908 | DOC-019 | draw first, rewrite the skill after Dylan approves | Why: Dylan asked to see options before the skill changes
- 1798255124 | DOC-020 | exempt only hashes that match their own fact id | Why: a real secret in the manifest must still fail
- 1798255879 | DOC-019 | one drawn object per project, lettering of its own, motion with weight | Why: Dylan liked round 2 more but asked for more attractive art
- 1798257070 | DOC-019 | no style categories, only shared limits | Why: Dylan: quiero que sea universal y no este encasillado en categorias
- 1798257343 | DOC-019 | amount of color, line and motion comes from five answers | Why: criterion 2 asks how much, Dylan asked for no categories
- 1798257710 | DOC-019 | tono = five answers, no categories | Why: Dylan's words in docs/pilot/style/DECISION.md
- 1798258889 | DOC-019 | order of work is one step at a time | Why: first test drew six images in one go and came out flat
- 1798258918 | deadline decision/DOC-019-1798257662/1798258562 | REVERSIBLE_AND_LOG | Option: tono = five answers with evidence (lettering, line, color, motion, space), no style categories; Why: Dylan: 'es que quiero que sea universal y no esté encasillado en categorias'; approved the result with 'me gusta'; no money, accounts, publishing or scope expansion.
- 1798263455 | DOC-019 | the agent does not write the approval for Dylan | Why: claude-6 needs a confirmation made by the person
- 1798335726 | DOC-015 | private repo stays in English; inventario in Spanish | Why: Dylan saw them rendered and approved all
