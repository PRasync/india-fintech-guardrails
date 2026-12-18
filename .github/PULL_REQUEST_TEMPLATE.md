## What changed

## Source (for rule changes)
Link and the date you read it:

## Checks
- [ ] `python3 tools/make_rules.py && python3 tools/check_skill.py`
- [ ] `python3 -m unittest discover -s tests -v`
- [ ] New detector: one test that fires, one near miss that does not
- [ ] No credential-shaped strings committed (use `build_fixture.fake(...)`)
