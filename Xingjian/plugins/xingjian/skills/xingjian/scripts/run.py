import runpy
from pathlib import Path
runpy.run_path(str(Path(__file__).resolve().parents[3]/'xingjian.py'),run_name='__main__')
