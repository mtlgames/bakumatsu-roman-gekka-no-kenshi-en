"""Run the skill's patchaudit.py with its read size a whole number of 2352-byte sectors (D28).

patchaudit.py reads the decoded image in 16 MiB chunks and splits each chunk into blocks; 16 MiB is not a multiple of
2352, so on a raw PS1 .bin its per-sector counts drift after the first chunk and it reports sectors xdelta copied as
"carried verbatim". 301056 = lcm(2352, 2048), so the chunk below is whole sectors for raw and ISO images alike.
Usage: same arguments as patchaudit.py; the skill's scripts folder is the first argument.
    python -X utf8 tools/patchaudit_aligned.py SCRIPTS ORIG PATCH [--built ...] [--max-carry ...] [--xdelta ...]
"""
import sys

sys.path.insert(0, sys.argv[1])
import patchaudit  # noqa: E402

patchaudit.CHUNK = 301056 * 56  # 16.1 MiB, whole 2352-, 2048- and 512-byte blocks

if __name__ == "__main__":
    sys.exit(patchaudit.main(sys.argv[2:]))
