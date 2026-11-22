"""Notebook'u yerelde hücre hücre çalıştırır; çıktı konsola/log dosyasına yazılır.

Kullanım:  .venv\\Scripts\\python run_notebook_local.py [smoke|full]
Kesilirse aynı komutla yeniden başlatın; notebook kaldığı yerden devam eder.
"""
import json, os, sys, time, traceback
from pathlib import Path

import matplotlib
matplotlib.use("Agg")

HERE = Path(__file__).resolve().parent
os.environ["JNU_MODE"] = sys.argv[1] if len(sys.argv) > 1 else "smoke"
os.environ.setdefault("JNU_PROJECT", str(HERE / "JNU_CTG_Tez"))
os.environ.setdefault("JNU_DATA", r"C:\Users\ATILLAMERCIMEK\Downloads\JNU-CTG\JNU-CTG")
os.environ.setdefault("JNU_LEGACY", str(HERE / "eski_ciktilar"))
os.environ.setdefault("JNU_LOCAL", str(HERE / "JNU_CTG_Tez" / "_local_work"))

nb = json.load(open(HERE / "JNU_CTG_Asfiksi_Dengeleme.ipynb", encoding="utf-8"))
g = {"__name__": "__main__"}
for i, c in enumerate(nb["cells"]):
    if c["cell_type"] != "code":
        continue
    t0 = time.time()
    print(f"\n===== hücre {i} =====", flush=True)
    try:
        exec(compile("".join(c["source"]), f"cell{i}", "exec"), g)
    except Exception:
        traceback.print_exc()
        print(f"HATA: hücre {i}", flush=True)
        sys.exit(1)
    print(f"----- hücre {i} tamam ({time.time() - t0:.1f}s)", flush=True)
print("TÜM HÜCRELER TAMAM", flush=True)
os._exit(0)  # Windows'ta CUDA kapanışındaki çökme (0xC0000409) çıkış kodunu bozmasın
