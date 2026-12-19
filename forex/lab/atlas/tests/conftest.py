import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.abspath(os.path.join(HERE, ".."))
COMMON = os.path.abspath(os.path.join(HERE, "..", "..", "common"))
for p in (COMMON, PARENT):
    if p not in sys.path:
        sys.path.insert(0, p)
