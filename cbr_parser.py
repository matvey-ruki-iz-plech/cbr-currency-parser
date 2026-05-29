"""Парсер курсов валют ЦБ РФ за период.

Скачивает данные с публичного XML-API Банка России (api.cbr.ru),
фильтрует по списку валют, сохраняет в CSV для анализа.
"""

import argparse
import csv
import sys
from datetime import date, timedelta
from urllib.request import urlopen
from xml.etree import ElementTree as ET

CBR_URL = "https://www.cbr.ru/scripts/XML_daily.asp?date_req={date}"


def fetch_rates(d: date) -> list[dict]:
    """Скачать курсы на конкретную дату. Вернуть список валют."""
    url = CBR_URL.format(date=d.strftime("%d/%m/%Y"))
    with urlopen(url, timeout=10) as resp:
        xml_bytes = resp.read()
    root = ET.fromstring(xml_bytes)
    rates = []
    for valute in root.findall("Valute"):
        char_code = valute.find("CharCode").text
        nominal = int(valute.find("Nominal").text)
        value = float(valute.find("Value").text.replace(",", "."))
        rates.append({
            "date": d.isoformat(),
            "currency": char_code,
            "nominal": nominal,
            "rate_rub": value,
            "rate_per_unit": round(value / nominal, 4),
        })
    return rates


def iterate_dates(start: date, end: date):
    cur = start
    while cur <= end:
        yield cur
        cur += timedelta(days=1)


def parse_args():
    parser = argparse.ArgumentParser(
        description="Fetch CBR (Russian Central Bank) exchange rates for a date range",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--start",
        type=date.fromisoformat,
        default=date.today() - timedelta(days=7),
        help="Start date in YYYY-MM-DD format",
    )
    parser.add_argument(
        "--end",
        type=date.fromisoformat,
        default=date.today(),
        help="End date in YYYY-MM-DD format",
    )
    parser.add_argument(
        "--currencies",
        nargs="+",
        default=["USD", "EUR", "CNY"],
        help="Currency char_codes (USD EUR CNY GBP ...)",
    )
    parser.add_argument(
        "--output",
        default="rates.csv",
        help="Output CSV file name",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    if args.start > args.end:
        print("Error: start date is later than end date.", file=sys.stderr)
        sys.exit(1)

    currencies_filter = {c.upper() for c in args.currencies}
    rows = []
    for d in iterate_dates(args.start, args.end):
        try:
            day_rates = fetch_rates(d)
        except Exception as e:
            print(f"Skip {d}: {e}", file=sys.stderr)
            continue
        for row in day_rates:
            if row["currency"] in currencies_filter:
                rows.append(row)

    if not rows:
        print("No rates found. Check date range and currency list.", file=sys.stderr)
        sys.exit(2)

    with open(args.output, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print(f"Saved {len(rows)} rows to {args.output}")
    print(f"Period: {args.start} - {args.end}")
    print(f"Currencies: {', '.join(sorted(currencies_filter))}")


if __name__ == "__main__":
    main()
