"""Group TIMs from tools/tim.py scan by identical pixel data; copy one PNG per group into OUT and write groups.tsv.

  python -X utf8 tools/timdedupe.py work/tims work/tims_u
"""
import hashlib
import os
import shutil
import sys

from PIL import Image


def main():
    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    groups = {}
    order = []
    with open(os.path.join(src, "index.tsv"), encoding="utf-8") as f:
        next(f)
        for line in f:
            row = line.rstrip("\n").split("\t")
            h = hashlib.sha1(Image.open(os.path.join(src, row[0])).tobytes()).hexdigest()
            if h not in groups:
                groups[h] = []
                order.append(h)
            groups[h].append(row)
    with open(os.path.join(out, "groups.tsv"), "w", encoding="utf-8", newline="\n") as f:
        f.write("png\tcopies\tw\th\tvram\tsources\n")
        for h in order:
            rows = groups[h]
            shutil.copy(os.path.join(src, rows[0][0]), os.path.join(out, rows[0][0]))
            f.write("%s\t%d\t%s\t%s\t%s\t%s\n" % (rows[0][0], len(rows), rows[0][5], rows[0][6], rows[0][4],
                                                 " ".join("%s@%s" % (os.path.basename(r[1]), r[2]) for r in rows)))
    print("%d unique of %d" % (len(order), sum(len(g) for g in groups.values())))


if __name__ == "__main__":
    main()
