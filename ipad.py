"""Old name for start.py, kept so `python ipad.py` still works. Use start.py instead."""
import os
import runpy
import sys

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    sys.argv[0] = os.path.join(here, "start.py")
    runpy.run_path(sys.argv[0], run_name="__main__")
