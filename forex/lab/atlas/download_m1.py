import sys, os
FOREX = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))  # the forex/ folder
sys.path.insert(0, (FOREX + "/lab/common"))
import oanda_data as o
for ins in sys.argv[1].split(","):
    d = o.load(ins, "M1", "2021-01-01", verbose=False)
    print(ins, len(d), d.time.min(), d.time.max(), flush=True)
