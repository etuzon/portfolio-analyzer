"""Print reproducible normalized document text at a selected offset or matching term."""
import argparse
import re
from evidence import checked_inputs, load_doc, visible, draw


def excerpts(cik, text, regex, before, after, limit):
    print(cik)
    locs = ([int(regex)] if regex.isdigit() else
            [m.start() for m in re.finditer(regex, text, flags=re.I)])
    end = -1
    n = 0
    for i in locs:
        if i < end:
            continue
        print(i, text[max(0, i - before): i + after])
        n += 1
        end = i + after
        if n == limit:
            break


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("id", help="One of the 192 ten-digit CIKs or a one-based sample row number")
    p.add_argument("regex", help="Case-insensitive expression or a zero-based character offset")
    p.add_argument("limit", type=int, nargs="?", default=4)
    p.add_argument("after", type=int, nargs="?", default=180)
    p.add_argument("before", type=int, nargs="?", default=60)
    args = p.parse_args()
    m, d = checked_inputs()
    group = [args.id] if len(args.id) == 10 else list(draw())[int(args.id) - 1][4:7]
    for cik in group:
        print(m[cik]["name"])
        excerpts(cik, visible(load_doc(d[cik])), args.regex, args.before, args.after, args.limit)
