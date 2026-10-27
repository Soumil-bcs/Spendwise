# Spendwise roadmap

Work top to bottom. For each milestone: open a GitHub Issue, branch (`git switch -c m1-menu-loop`), commit small, open a PR, merge.
Rule: you write the code. Ask for hints and reviews, not solutions.

## Milestone 1: Make it work (one file, `spendwise.py`)
- [x] Menu loop: `1) Add  2) List  3) Quit`
- [x] Each expense is a dict: `id`, `amount`, `category`, `note`, `date`
- [x] Date comes from `datetime.date.today()`
- [x] Every bad-input case below is handled
- [x] List prints a neat table
- [x] Done when: 3 expenses added and listed. Commit.

### Design worksheet (fill in BEFORE coding)
| User does this | What should happen? |
|---|---|
| Amount: `abc` |valueerror, ask for input again|
| Amount: `-5` |value cannot be negative, ask again |
| Amount: `0` |value has to be positive, ask again |
| Amount: empty |valueerror, ask again |
| Category: empty |error, asks again |
| Menu choice: `9` |please input a valid menu number |
| List with no expenses |prints message that list is empty |

## Milestone 2: Make it remember (JSON)
- [x] Save to `expenses.json`, load on startup
- [x] Missing file (first run) handled
- [x] Corrupted file handled
- [x] Uses `with open(...)`
- [x] Decision written down: save on every add, or only on quit? Why?(on every add because if the system crashes progress isnt lost)

## Milestone 3: Make it clean (package)
- [x] `spendwise/` package: `models.py`, `storage.py`, `reports.py`, `cli.py`
- [x] `Expense` dataclass
- [x] No `print()` / `input()` outside `cli.py`
- [x] Type hints on every function

## Milestone 4: Tests
- [x] `pip install pytest`, create `tests/`
- [x] Tests for `reports.py` (empty, one item, mixed months)
- [x] Tests for `storage.py` using `tmp_path`
- [x] One feature written test-first
- [x] 10+ tests passing

## Milestone 5: argparse CLI
- [x] Subcommands: `add`, `list`, `summary`, `delete`, `budget`
- [x] Filters: `--category`, `--month`
- [x] 80% budget warning
- [x] Non-zero exit code on errors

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
