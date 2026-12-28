# Paste this whole file into one cell of a Kaggle notebook and run it.
import shutil
import subprocess
import sys
from pathlib import Path

INPUT = Path("/kaggle/input")
WORKING = Path("/kaggle/working")

# 1. Install YOLO
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "ultralytics", "onnx", "onnxslim"], check=True)
import torch
from ultralytics import YOLO

if not torch.cuda.is_available():
  raise SystemExit("No GPU. Open Settings > Accelerator, choose GPU T4 x2, and run this again.")

# 2. Find the uploaded data
found = list(INPUT.rglob("data.yaml"))
if not found:
  raise SystemExit("Can't find the data. Use Add Input to add the pid-symbols dataset.")
data = found[0]
config = WORKING / "data.yaml"
config.write_text(f"path: {data.parent}\n" + data.read_text())
print("data found in", data.parent)

# 3. Train, starting from a model that already knows everyday objects
model = YOLO("yolo11s.pt")
model.train(data=str(config), epochs=40, imgsz=1024, batch=8, device=0,
            flipud=0.5, project=str(WORKING), name="symbols", exist_ok=True)

# 4. Check the best version and show the score for each symbol type
best = YOLO(WORKING / "symbols" / "weights" / "best.pt")
best.val(data=str(config), imgsz=1024, device=0)

# 5. Save a light copy that runs on a laptop
exported = best.export(format="onnx", imgsz=1024)
shutil.copy(exported, WORKING / "symbols.onnx")
print("DONE. Download symbols.onnx from the Output panel.")
