#!/usr/bin/env python3
"""Build the daily facilities request summary from the practice feed."""

import json
import urllib.request
from collections import Counter
from decimal import Decimal
from pathlib import Path

FEED_URL = "https://lamis.badboyidrisov.workers.dev/practice/feed/2be12b1d405cb9ee852f77dbf0dbeb76/today.json"
CATEGORIES = [
    "Вывоз мусора",
    "Канцелярия",
    "Кондиционеры",
    "Мебель",
    "Сантехника",
    "Уборка",
    "Электрика",
]
CATEGORY_BY_KEY = {name.casefold(): name for name in CATEGORIES}


def normalized(value):
    return str(value).strip().casefold()


def main():
    request = urllib.request.Request(
        FEED_URL,
        headers={
            "Accept": "application/json",
            "User-Agent": (
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"), parse_float=Decimal)

    report_date = payload["date"]
    if not isinstance(report_date, str) or len(report_date) != 10:
        raise ValueError(f"Unexpected feed date: {report_date!r}")

    unique = []
    seen_ids = set()
    for item in payload["requests"]:
        request_id = item["id"]
        if request_id not in seen_ids:
            seen_ids.add(request_id)
            unique.append(item)

    not_cancelled = [
        item for item in unique if normalized(item["status"]) != "отменена"
    ]
    completed_count = sum(
        normalized(item["status"]) == "выполнена" for item in unique
    )

    counts = Counter()
    total_cost = Decimal(0)
    for item in not_cancelled:
        category_key = normalized(item["category"])
        if category_key not in CATEGORY_BY_KEY:
            raise ValueError(f"Unknown category: {item['category']!r}")
        counts[CATEGORY_BY_KEY[category_key]] += 1
        cost = item.get("cost")
        if cost is not None:
            total_cost += Decimal(str(cost))

    most_common_count = max(counts.values())
    most_common_category = min(
        category for category, count in counts.items()
        if count == most_common_count
    )
    if total_cost != total_cost.to_integral_value():
        raise ValueError(f"Costs do not sum to whole som: {total_cost}")

    report = (
        f"Дата: {report_date}\n"
        f"Всего заявок: {len(unique)}\n"
        f"Выполнено: {completed_count}\n"
        f"Самая частая категория: {most_common_category}\n"
        f"Сумма расходов: {int(total_cost)} сум\n"
    )
    output_path = Path("07-autopilot/reports") / f"{report_date}.md"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report, encoding="utf-8")
    print(f"Summary written to {output_path}")


if __name__ == "__main__":
    main()
