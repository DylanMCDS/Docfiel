# Lessons (uak learn)

Append-only. Format: - N | epoch | agent | task | paths | text. `uak recall` and `uak next` show the ones for your paths.

- 1 | 1798235168 | claude-4 | DOC-002 | plugin/scripts/docfiel/model.py,docs/contracts/,tests/fixtures/contract/,tests/test_model.py | a Fact value with a lone surrogate loads but Fact.hash raises UnicodeEncodeError · plugin/scripts/docfiel/model.py · detectors decode files with errors='replace'
- 2 | 1798235323 | claude-3 | DOC-003 | docs/pilot/usports/ | CI runs ruff on every .py, docs/ included, but smoke-project only runs pytest · .uak/bin/smoke-project · run uv run ruff check . before uak done
- 3 | 1798235675 | claude-5 | DOC-005 | plugin/scripts/docfiel/detectors/python.py,tests/test_detect_python.py,tests/fixtures/python/ | a static detector that resolves a name to a module constant invents facts · detectors · drop names rebound by params, augassign, blocks or imports before resolving
- 4 | 1798235811 | claude-5 | DOC-007 | plugin/scripts/docfiel/checks/visuals.py,tests/test_check_visuals.py,tests/fixtures/visuals/ | CSS safety scan misses non-hex escapes, /* inside strings and text after a child of <style> · plugin/scripts/docfiel/checks/visuals.py · test each variant
- 5 | 1798235884 | claude-5 | DOC-006 | plugin/scripts/docfiel/detectors/node.py,tests/test_detect_node.py,tests/fixtures/node/ | pattern-based detectors report guesses as detected when names are shadowed or a value cannot be resolved · plugin/scripts/docfiel/detectors/ · emit not_detected and add a negative test per case
- 6 | 1798236416 | claude-3 | DOC-011 | plugin/skills/visuals/ | review of DOC-011, minor and open: rects under rx corners in the svg.md skeleton; contrast unchecked after H/V paths; $TMP undefined in review.md; '15 %' unmeasured; init must report a checkout behind its remote · plugin/skills/visuals/ · fix them when you next edit the skill or write init
