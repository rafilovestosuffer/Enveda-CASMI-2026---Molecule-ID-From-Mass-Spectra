"""child-004: v18 fork (parent 0.433) + ONE lever: gated MassBank reference retrieval as a post-processing cell.

    python EXP/EXP002/children/child-004/build.py

The cell is rajrajak99/casmi26-apex-v220-sovereign-massbank section 10 (Apache 2.0), copied unchanged into
massbank_cell_v220.py. It filters to CC BY / CC0 records and drops the is_casmi_subset rows. A MassBank structure goes
to rank 1 when its mean sqrt-intensity cosine over the molecule's spectra is >= 0.50 and beats the runner-up by >= 0.10
(10 ppm neutral mass, same ion mode). Ours: the cell is wrapped so any failure leaves v18's submission.csv untouched.
Dataset: samartalwar/casmi-2026-spectral-library-massbankharmonized (CC BY-NC-SA 4.0 compilation, per-record licenses).
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from v18_child import build  # noqa: E402

cell = (HERE / "massbank_cell_v220.py").read_text(encoding="utf-8").replace(chr(13) + chr(10), chr(10))
body = "\n".join("    " + l if l.strip() else l for l in cell.splitlines())
wrapped = ("# child-004: v220 gated MassBank retrieval (Apache 2.0), wrapped so a failure keeps v18's submission.csv\n"
           "import shutil as _c4_sh\n"
           "_c4_sh.copyfile('submission.csv', 'submission_v18.csv')\n"
           "try:\n" + body + "\n"
           "except Exception as _c4_e:\n"
           "    print('child-004 MassBank step FAILED -> v18 submission restored:', repr(_c4_e), flush=True)\n"
           "    _c4_sh.copyfile('submission_v18.csv', 'submission.csv')\n")
print("built", build("enveda-exp002-c004-massbank", [], ["samartalwar/casmi-2026-spectral-library-massbankharmonized"],
                     append_cells=[wrapped]))
