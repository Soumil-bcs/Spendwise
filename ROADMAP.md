# Spendwise roadmap

Work top to bottom. For each milestone: open a GitHub Issue, branch (`git switch -c m1-menu-loop`), commit small, open a PR, merge.
Rule: you write the code. Ask for hints and reviews, not solutions.

## Milestone 1: Make it work (one file, `spendwise.py`)
- [ ] Menu loop: `1) Add  2) List  3) Quit`
- [ ] Each expense is a dict: `id`, `amount`, `category`, `note`, `date`
- [ ] Date comes from `datetime.date.today()`
- [ ] Every bad-input case below is handled
- [ ] List prints a neat table
- [ ] Done when: 3 expenses added and listed. Commit.

### Design worksheet (fill in BEFORE coding)
| User does this | What should happen? |
|---|---|
| Amount: `abc` | |
| Amount: `-5` | |
| Amount: `0` | |
| Amount: empty | |
| Category: empty | |
| Menu choice: `9` | |
| List with no expenses | |

## Milestone 2: Make it remember (JSON)
- [ ] Save to `expenses.json`, load on startup
- [ ] Missing file (first run) handled
- [ ] Corrupted file handled
- [ ] Uses `with open(...)`
- [ ] Decision written down: save on every add, or only on quit? Why?

## Milestone 3: Make it clean (package)
- [ ] `spendwise/` package: `models.py`, `storage.py`, `reports.py`, `cli.py`
- [ ] `Expense` dataclass
- [ ] No `print()` / `input()` outside `cli.py`
- [ ] Type hints on every function

## Milestone 4: Tests
- [ ] `pip install pytest`, create `tests/`
- [ ] Tests for `reports.py` (empty, one item, mixed months)
- [ ] Tests for `storage.py` using `tmp_path`
- [ ] One feature written test-first
- [ ] 10+ tests passing

## Milestone 5: argparse CLI
- [ ] Subcommands: `add`, `list`, `summary`, `delete`, `budget`
- [ ] Filters: `--category`, `--month`
- [ ] 80% budget warning
- [ ] Non-zero exit code on errors

## Milestone 6: Polish
- [ ] `pyproject.toml` with a `spendwise` command
- [ ] README with example output
- [ ] `ruff` clean
- [ ] GitHub Actions: pytest + ruff
- [ ] `export --csv`

## Milestone 7: Web API
- [ ] SQLite storage (only `storage.py` changes)
- [ ] FastAPI endpoints + Pydantic validation
- [ ] `TestClient` tests
- [ ] CLI and API share one database
