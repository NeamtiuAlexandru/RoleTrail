from datetime import date
import os
import random
import time
from pathlib import Path


def reserve(folder: Path) -> None:
    directory = folder / date.today().isoformat()
    directory.mkdir(parents=True, exist_ok=True)
    for slot in range(int(os.getenv("PREFILL_DAILY_LIMIT", "10"))):
        try:
            (directory / str(slot)).touch(exist_ok=False)
            return
        except FileExistsError:
            continue
    raise RuntimeError("Daily browser limit reached")


def delay() -> None:
    low = int(os.getenv("PREFILL_DELAY_MIN_MS", "250"))
    high = int(os.getenv("PREFILL_DELAY_MAX_MS", "850"))
    time.sleep(random.uniform(low, high) / 1000)
