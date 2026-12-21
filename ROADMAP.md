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
- [x] `pyproject.toml` with a `spendwise` command
- [x] README with example output
- [x] `ruff` clean
- [x] GitHub Actions: pytest + ruff
- [x] `export --csv`

## Milestone 7: Web API

### Design decisions (SQLite)
| Question | Decision |
|---|---|
| Database file | `spendwise.db` in `~/.spendwise/`, next to the JSON files |
| Who assigns ids | The database (`INTEGER PRIMARY KEY AUTOINCREMENT`), not `next_id()` |
| API shape | New row-level functions: `add_expense`, `get_expenses`, `delete_expense`, `set_budget`, `get_budget` |
| Old JSON functions | Stay until the CLI switches over in the last step |
| Money | Integer cents in the database; floats outside `storage.py` (use `round`, not `int`) |
| Existing JSON data | Not migrated; old JSON files are ignored |
| Corrupt database | Same as JSON: rename to `.bak`, raise `CorruptFileError` (close the connection first) |

### Design decisions (CLI migration)
| Question | Decision |
|---|---|
| One database path | `storage.default_db_path()`; the API's `get_db_path` calls it too |
| CLI commands | `add`, `list`, `delete`, `budget`, `summary`, `export` all use the SQLite functions |
| Ids | `add_expense` returns the new id; the CLI no longer calls `next_id()` |
| Corrupt database | Message on stderr naming the backup, continue with an empty list; the next call starts a fresh database |
| Old JSON code | Removed after the switch: JSON functions, `next_id`, `deletion`, and their tests |

- [x] SQLite storage (only `storage.py` changes)
- [x] FastAPI endpoints + Pydantic validation
- [x] `TestClient` tests
- [x] CLI and API share one database