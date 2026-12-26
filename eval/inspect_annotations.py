from pathlib import Path
import numpy as np

folder = Path("data/raw/DigitizePID_Dataset/0")

for path in sorted(folder.glob("*.npy")):
  data = np.load(path, allow_pickle=True)
  print(f"\n=== {path.name} ===")
  print("type:", type(data), "| shape:", data.shape, "| entries:", len(data))
  print(data[:3])