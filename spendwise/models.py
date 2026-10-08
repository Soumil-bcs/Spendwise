from dataclasses import dataclass, asdict
import datetime
import json


@dataclass
class Expense:
    id: int
    date: str
    amount: float
    category: str
    note: str