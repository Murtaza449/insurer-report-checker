"""Remove chosen figures from results.csv so that figures.py asks them again.

Usage:  python redo.py "AIA:Operating profit after tax" "FWD:New business margin"
"""
import csv
import sys

from figures import RESULTS


def remove(path, chosen):
    with path.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        columns, rows = reader.fieldnames, list(reader)
    keep = [row for row in rows if f"{row['company']}:{row['figure']}" not in chosen]
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, columns)
        writer.writeheader()
        writer.writerows(keep)
    return len(rows) - len(keep)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    print(f"Removed {remove(RESULTS, set(sys.argv[1:]))} figures. Now run: python figures.py")
