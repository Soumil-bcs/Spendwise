# Spendwise

A command-line expense tracker built in Python. Add expenses, list and filter
them, set a monthly budget with an 80% warning, and export to CSV.

## Install

Requires Python 3.10 or newer.

```powershell
git clone https://github.com/Soumil-bcs/Spendwise.git
cd Spendwise
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .
```

This installs a `spendwise` command. Check it with `spendwise --help`.

## Usage

```text
spendwise {add,list,summary,delete,budget,export} ...
```

### Add an expense

`spendwise add AMOUNT CATEGORY [NOTE]`

```console
$ spendwise add 12.50 food "lunch"
Added expense #1: $12.50 (food) on 2026-12-17
$ spendwise add 40 transport "train pass"
Added expense #2: $40.00 (transport) on 2026-12-17
$ spendwise add 8.25 food "coffee beans"
Added expense #3: $8.25 (food) on 2026-12-17
```

### List expenses

`spendwise list [--category CATEGORY] [--month YYYY-MM]`

```console
$ spendwise list
-------------------------------------------------------
ID    Date          Amount   Category     Note
-------------------------------------------------------
1     2026-12-17    12.50    food         lunch
2     2026-12-17    40.00    transport    train pass
3     2026-12-17    8.25     food         coffee beans
-------------------------------------------------------
```

Filter by category:

```console
$ spendwise list --category food
-------------------------------------------------------
ID    Date          Amount   Category     Note
-------------------------------------------------------
1     2026-12-17    12.50    food         lunch
3     2026-12-17    8.25     food         coffee beans
-------------------------------------------------------
```

### Delete an expense

`spendwise delete ID`

```console
$ spendwise delete 2
Expense has been successfully deleted
```

### Set a budget and see a summary

`spendwise budget AMOUNT` sets a monthly budget.
`spendwise summary [--month YYYY-MM]` shows what you have spent and warns you
when you pass 80% of the budget.

```console
$ spendwise summary --month 2026-12
Total        $   20.75 (budget $25.00, 83% used)
Warning! Your budget has exceeded 80%!
```

At 100% or more you get an alert instead:

```console
$ spendwise summary --month 2026-12
Total        $   20.75 (budget $20.00, 104% used)
Alert! You have reached your budget limit!
```

### Export to CSV

`spendwise export --csv FILE [--category CATEGORY] [--month YYYY-MM]`

```console
$ spendwise export --csv expenses.csv
Exported 3 to expenses.csv
```

```text
id,date,amount,category,note
1,2026-12-17,12.5,food,lunch
2,2026-12-17,40.0,transport,train pass
3,2026-12-17,8.25,food,coffee beans
```

### Errors

Bad input prints a message and exits with a non-zero code, so scripts and CI
can tell something went wrong.

```console
$ spendwise add abc food
usage: spendwise add [-h] amount category [note]
spendwise add: error: argument amount: Please insert a number!
$ echo $LASTEXITCODE
2

$ spendwise delete 99
A ValueError has been raised. No such id exists or expenses list is empty
$ echo $LASTEXITCODE
1
```

## Where your data lives

Everything is stored in `~/.spendwise/` (for example
`C:\Users\<you>\.spendwise\`):

- `expenses.json` holds your expenses.
- `budget.json` holds your monthly budget.

If a file is corrupted, Spendwise renames it to `*.json.bak` and starts a fresh
one, so nothing is lost silently.

## Development

```powershell
pip install -e ".[dev]"
pytest
ruff check .
ruff format --check .
```

GitHub Actions runs the same three checks on every push to `master` and on every
pull request.

## Project layout

```text
spendwise/
  models.py    Expense dataclass
  storage.py   JSON load/save, CSV export, data folder
  reports.py   totals, filters, budget percentage
  cli.py       argparse commands and all printing
tests/         pytest tests
```
