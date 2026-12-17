import os, sys, json
sys.path.insert(0, os.getcwd())
import run_r1 as R
m = "nvidia/nemotron-3.5-super-vl-120b-a12b"
R.MODELS[m] = 2
R.phase2(m)
print("FINISHED", flush=True)
