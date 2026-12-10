"""Carry pipeline state between runs through the artifact DB (doc meta/pipeline),
because each scheduled run starts from a fresh clone.

python3 state.py import FILE   # FILE = the data of meta/pipeline, as JSON
python3 state.py export        # prints compact JSON to write back to meta/pipeline
"""
import json, sys
from common import path, load, save

FILES = {"used": "used.json", "rotation": "rotation.json", "headlines": "headlines.json"}

if __name__ == "__main__":
    if sys.argv[1] == "import":
        data = load(sys.argv[2], {}) or {}
        for k, f in FILES.items():
            if k in data:
                save(path("state", f), data[k])
        print("imported " + ", ".join(k for k in FILES if k in data))
    else:
        print(json.dumps({k: load(path("state", f)) for k, f in FILES.items()}, ensure_ascii=False, separators=(",", ":")))
