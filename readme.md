# Spendwise

[![CI](https://github.com/Soumil-bcs/Spendwise/actions/workflows/ci.yml/badge.svg)](https://github.com/Soumil-bcs/Spendwise/actions/workflows/ci.yml)

A personal expense tracker I built to learn real software engineering. It has a
command-line app and a web API, and both use the same SQLite database.

## About this project

I'm a first-year university student, and Spendwise is the first project I've
built that is bigger than a single script. I started it in October 2026 as a
small menu loop in one file, and over about eleven weeks I grew it, one milestone at
a time, into a tested, packaged application with automated checks.

My goal was never just "make an expense tracker". I wanted to practice the
habits professional teams use: splitting code into clean layers, writing tests,
using a linter and a formatter, setting up continuous integration, and shipping
work through pull requests. The app itself is simple on purpose, so I could spend
my effort on how it is built.

## What it does

- **Track expenses** from the terminal: add, list, delete, and filter by category
  or month.
- **Set a monthly budget** and get a warning at 80% and an alert at 100% when you
  add an expense or ask for a summary.
- **Export to CSV**, with the same category and month filters.
- **Run as a web API** with six endpoints and automatic interactive docs.
- **Share one database**: an expense added with the command line shows up in the
  API, and the other way around.
- **Recover from a damaged database**: the broken file is moved aside to a
  timestamped backup, the user is told, and the app carries on with a fresh one.

## Quick facts

| | |
|---|---|
| Language | Python (3.10 or newer; automated checks run on 3.14) |
| Interfaces | Command-line app (`argparse`) and web API (FastAPI, Pydantic) |
| Storage | SQLite, using Python's built-in `sqlite3` |
| Testing | `pytest`, 131 automated tests |
| Quality checks | `ruff` linting and formatting, GitHub Actions on every pull request |
| Packaging | `pyproject.toml`, installs a `spendwise` command |
| Size | About 580 lines of application code and 1,100 lines of tests |
| Timeline | October to December 2026, 7 milestones, each merged through pull requests |

## Try it

These steps are for Windows PowerShell. The automated checks also run on Linux.

```powershell
git clone https://github.com/Soumil-bcs/Spendwise.git
cd Spendwise
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .
```

### Command line

```text
spendwise {add,list,summary,delete,budget,export} ...
```

```console
$ spendwise budget 50
Monthly budget set to $50.00
$ spendwise add 12.50 food "lunch"
Added expense #1: $12.50 (food) on 2026-12-21
$ spendwise add 8.25 food "coffee beans"
Added expense #2: $8.25 (food) on 2026-12-21
$ spendwise add 40 transport "train pass"
Added expense #3: $40.00 (transport) on 2026-12-21
Alert! You have reached your budget limit!
```

```console
$ spendwise list --category food
-------------------------------------------------------
ID    Date          Amount   Category     Note
-------------------------------------------------------
1     2026-12-21    12.50    food         lunch
2     2026-12-21    8.25     food         coffee beans
-------------------------------------------------------
$ spendwise summary --month 2026-12
Total        $   60.75 (budget $50.00, 122% used)
Alert! You have reached your budget limit!
$ spendwise export --csv expenses.csv
Exported 3 to expenses.csv
```

Bad input prints a clear message and exits with a non-zero code, so scripts and
automated checks can tell something went wrong:

```console
$ spendwise add abc food
usage: spendwise add [-h] amount category [note]
spendwise add: error: argument amount: Please insert a number!
$ echo $LASTEXITCODE
2
```

### Web API

```powershell
uvicorn spendwise.api:app
```

Then open <http://127.0.0.1:8000/docs> for the interactive documentation.

| Method | Path | What it does | Success |
|---|---|---|---|
| GET | `/expenses?category=&month=` | List expenses, optionally filtered | 200 |
| POST | `/expenses` | Create an expense | 201 |
| DELETE | `/expenses/{id}` | Delete an expense (404 if it does not exist) | 204 |
| GET | `/budget` | Read the monthly budget (404 if never set) | 200 |
| PUT | `/budget` | Set the monthly budget | 200 |
| GET | `/summary?month=YYYY-MM` | Total, budget, percent used and level | 200 |

```console
$ curl -X POST http://127.0.0.1:8000/expenses -H "Content-Type: application/json" \
       -d '{"amount": 5, "category": "food", "note": "snack"}'
{"id":4,"date":"2026-12-21","amount":5.0,"category":"food","note":"snack"}

$ curl "http://127.0.0.1:8000/summary?month=2026-12"
{"month":"2026-12","total":65.75,"budget":50.0,"percent_used":131.5,"level":"exceeded"}
```

Invalid requests (a negative amount, an empty category, a malformed month) are
rejected with a `422` response before any of my code runs. The rules are
declared in Pydantic models.

## How it is built

```text
   cli.py (argparse, printing)        api.py (FastAPI, Pydantic)
              \                              /
               \                            /
         reports.py (pure logic)     storage.py (SQLite)
                         \              /
                          models.py (Expense)
```

I kept the layers separate so each one can be tested and changed on its own.
The decisions I'm most glad I made:

- **Only `cli.py` prints, and only `storage.py` touches the database.** When I
  moved from JSON files to SQLite, the reporting code did not change at all, and
  the move from CLI-only to CLI plus API was mostly wiring.
- **Money is stored as integer cents.** Floating-point numbers can't represent
  amounts like 19.99 exactly, so the database holds whole cents and converts at
  the edge of `storage.py`.
- **The database assigns ids.** Two programs (the CLI and the API) can write at
  the same time, so a number picked by counting a list in memory could collide.
- **SQL always uses placeholders (`?`).** User text such as a note is stored as
  data and never run as SQL. There is a test that tries it.
- **The API gets its database path through a dependency.** Tests swap in a
  temporary file, so no test ever touches real user data.
- **Corrupt-file handling is explicit.** A damaged database is renamed to a
  timestamped backup and the user is told, instead of crashing or silently losing
  data. A locked database is not mistaken for a corrupt one.

## What I learned

**Python and program design**
- Splitting a program into modules with one job each, and why that makes
  changes cheap.
- Dataclasses, type hints on every function, and `pathlib` for file paths.
- Building a real command-line interface with `argparse`: subcommands, custom
  validators, helpful errors, and meaningful exit codes.

**Databases**
- Designing a small schema, using primary keys and `AUTOINCREMENT`, and
  `INSERT OR REPLACE` for a one-row table.
- Writing parameterized SQL, and why string-built SQL is a security risk.
- Transactions, commits and rollbacks, and closing connections properly. I
  learned that `with connection:` commits but does not close.
- Handling a damaged database file gracefully.

**Web APIs**
- Designing REST endpoints: methods, paths, and the right status codes (200, 201,
  204, 404, 422).
- Validating input with Pydantic models instead of hand-written checks.
- FastAPI dependency injection, and how it makes code easy to test.

**Testing**
- Writing 131 automated tests with `pytest`: fixtures, parametrized tests,
  temporary folders, `monkeypatch`, and capturing program output.
- Testing a web API without starting a server, using FastAPI's `TestClient`.
- Writing a test first and watching it fail, so I know it can catch the bug.
- Testing the connection between two parts, for example proving that data added
  through the CLI appears in the API.

**Tooling and workflow**
- Packaging a project with `pyproject.toml` so it installs a `spendwise` command.
- Linting and formatting with `ruff`.
- Setting up GitHub Actions so tests and lint run on every pull request.
- Working in small branches, writing clear commits, and merging through pull
  requests. I also kept a design log in `ROADMAP.md` of decisions and why I made
  them.

## Bugs I hit and what they taught me

| What went wrong | What I learned |
|---|---|
| `int(19.99 * 100)` gives `1998`, not `1999` | Never use floats for money. Round, and store integer cents. |
| A budget set with the CLI was saved in whatever folder I was in, so the summary never saw it. It surfaced while I was checking the README examples. | A default file path that is relative to the current folder fails silently. I removed the defaults and added tests that check where files end up. |
| The budget warning after `add` ignored the expense I had just added, because it used a list loaded before the insert. | Re-read the data after you change it. I added tests that fail without the fix. |
| `OperationalError` is a kind of `DatabaseError`, so a naive error handler would treat "database is locked" as corruption and move the file. | The order of `except` clauses matters. A temporary problem must never trigger a destructive recovery. |
| Renaming a corrupt file fails on Windows while a connection is still open. | Close resources before you rely on them being free. |
| `(x)` is not a one-item tuple in Python, but `(x,)` is. | Small syntax details cause real errors, and the error messages are worth reading carefully. |

## How I built it, and where I got help

I worked through seven milestones, and each one was a branch and a pull request:

| # | Milestone | Result |
|---|---|---|
| 1 | Make it work | A menu loop in one file, with input validation |
| 2 | Make it remember | Saving to a JSON file, handling missing and corrupt files |
| 3 | Make it clean | A package with models, storage, reports and a CLI module |
| 4 | Tests | The first `pytest` suite, including one feature written test-first |
| 5 | argparse CLI | Subcommands, filters, and the 80% budget warning |
| 6 | Polish | Packaging, `ruff`, GitHub Actions, CSV export, a README |
| 7 | Web API | SQLite storage, FastAPI endpoints, API tests, a shared database |

I used **Claude Code, an AI coding assistant, as a tutor and reviewer** throughout.
I'm being specific about this because I think it matters. It explained concepts,
reviewed my code, pointed out bugs, and set up repetitive scaffolding such as test
skeletons with the key assertions left blank for me to fill in. I wrote the main
logic: the storage functions, the API endpoints, the CLI migration, and the fixes
to the bugs it found. It also helped with some fixes when I asked, such as the
database corruption handling and removing dead code after the migration. I can
explain any part of the code, and the `ROADMAP.md` file records the rule I set for
myself: ask for hints and reviews, not finished solutions.

## Limits, and what I would do next

This is a learning project, so it has clear limits:

- It is a single-user tool that runs on one machine. It has no login, accounts,
  or hosting, and nobody besides me has used it.
- The API has no authentication.
- It supports one budget and one currency.
- Expenses can't be edited after they are created, only deleted and re-added.
- Old JSON data from my early milestones is not migrated to the database.

Ideas for next steps: an `update` command and `PATCH` endpoint, per-category
budgets, a simple web page that uses the API, and running the tests on several
Python versions in CI.

## Development

```powershell
pip install -e ".[dev]"
pytest
ruff check .
ruff format --check .
```

GitHub Actions runs the same three checks on every pull request.

## Project layout

```text
spendwise/
  models.py    Expense dataclass
  storage.py   SQLite functions, CSV export, data folder
  reports.py   totals, filters, budget percentage
  cli.py       command-line interface and all printing
  api.py       FastAPI app and Pydantic models
tests/         131 pytest tests (CLI, API, storage, reports)
ROADMAP.md     the plan, the milestones, and my design decisions
```

Your data lives in `~/.spendwise/spendwise.db` (on Windows,
`C:\Users\<you>\.spendwise\`).

## License

Released under the [MIT License](LICENSE).
