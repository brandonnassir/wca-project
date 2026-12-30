import subprocess
import pandas as pd
from io import StringIO
from pathlib import Path

MDB_PATH = Path("AP_IB_Assessment_2024.mdb")      # <- change this
TABLE_NAME = "AP_IB_Assessment_2024"             # <- change this

cmd = ["mdb-export", str(MDB_PATH), TABLE_NAME]
result = subprocess.run(cmd, capture_output=True, text=True)

# 1) If the command failed, show stderr
if result.returncode != 0:
    raise RuntimeError(
        "mdb-export failed\n"
        f"Command: {' '.join(cmd)}\n"
        f"Return code: {result.returncode}\n"
        f"STDERR:\n{result.stderr.strip()}"
    )

# 2) If it "succeeded" but produced nothing, show what we got
if not result.stdout.strip():
    raise RuntimeError(
        "mdb-export produced no CSV output (stdout empty).\n"
        f"Command: {' '.join(cmd)}\n"
        f"STDERR:\n{result.stderr.strip()}"
    )

# 3) Now parse
df = pd.read_csv(StringIO(result.stdout))
print(df.head())
print(f"\nRows: {len(df):,}  Cols: {len(df.columns):,}")
