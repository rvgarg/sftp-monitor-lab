"""Write synthetic files for the monitor to deliver: python3 make_test_files.py [folder] [large_mib]"""

import sys
from pathlib import Path


def make(folder, large_mib=5):
    folder = Path(folder)
    row = b"1001,SYNTHETIC,42.00\n"
    large = row * (large_mib * 1024 * 1024 // len(row))
    files = {
        "orders.csv": b"id,partner,amount\n" + row,
        "empty.csv": b"",
        "large.csv": large,
        "bad*name.csv": row,  # the monitor refuses this one
    }
    for name, content in files.items():
        # written as .part and renamed, so the monitor never reads half a file
        part = folder / f"{name}.part"
        part.write_bytes(content)
        part.rename(folder / name)
    return list(files)


if __name__ == "__main__":
    args = sys.argv[1:]
    for name in make(args[0] if args else "data/outbound", *map(int, args[1:2])):
        print(name)
