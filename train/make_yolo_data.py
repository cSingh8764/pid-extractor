import random
import shutil
from pathlib import Path
import numpy as np
from PIL import Image

LABELS = Path("data/raw/DigitizePID_Dataset")
IMAGES = Path("data/raw/image_2")
OUTPUT = Path("data/yolo")
TILE = 1024
OVERLAP = 128  # wider than the biggest symbol at half size

# The dataset numbers its symbol types from 1 to 32. Types that look the same share a name.
NAMES = {number: f"valve_{number}" for number in range(1, 17)}
NAMES.update({17: "flange_17", 18: "flange_18", 19: "flange_19", 20: "reducer",
              21: "flange_end", 22: "coil", 23: "insulation", 24: "arrow", 25: "valve_25",
              26: "circle", 27: "circle", 28: "circle_one_line", 29: "circle_two_lines",
              30: "square", 31: "circle_in_square", 32: "square"})
CLASSES = list(dict.fromkeys(NAMES.values()))  # every name once, in order


def get_starts(length):
  # Where each tile begins along one side
  if length <= TILE:
    return [0]
  return list(range(0, length - TILE, TILE - OVERLAP)) + [length - TILE]


def get_symbols(number):
  # Every symbol on a drawing at half size: (class number, left, top, right, bottom)
  symbols = []
  data = np.load(LABELS / str(number) / f"{number}_symbols.npy", allow_pickle=True)
  for symbol_id, (x1, y1, x2, y2), symbol_type in data:
    name = NAMES[int(symbol_type)]
    symbols.append((CLASSES.index(name), min(x1, x2) / 2, min(y1, y2) / 2,
                    max(x1, x2) / 2, max(y1, y2) / 2))
  return symbols


def make_label(symbol, x, y):
  # Turns one symbol into a YOLO line, or None if too little of it is in this tile
  kind, left, top, right, bottom = symbol
  area = (right - left) * (bottom - top)
  left, right = max(left - x, 0), min(right - x, TILE)
  top, bottom = max(top - y, 0), min(bottom - y, TILE)
  if right <= left or bottom <= top or (right - left) * (bottom - top) < 0.7 * area:
    return None
  # YOLO wants the middle and the size, as fractions of the tile
  return (f"{kind} {(left + right) / 2 / TILE:.6f} {(top + bottom) / 2 / TILE:.6f} "
          f"{(right - left) / TILE:.6f} {(bottom - top) / TILE:.6f}")


def save_drawing(number, group):
  image = Image.open(IMAGES / f"{number}.jpg").convert("L")
  image = image.resize((image.width // 2, image.height // 2), Image.Resampling.LANCZOS)
  symbols = get_symbols(number)
  for y in get_starts(image.height):
    for x in get_starts(image.width):
      name = f"{number}_{x}_{y}"
      lines = [make_label(symbol, x, y) for symbol in symbols]
      lines = [line for line in lines if line]
      image.crop((x, y, x + TILE, y + TILE)).save(OUTPUT / "images" / group / f"{name}.jpg", quality=85)
      (OUTPUT / "labels" / group / f"{name}.txt").write_text("\n".join(lines))


if __name__ == "__main__":
  # Leave out the 50 drawings set aside for the final test
  test_set = {int(line) for line in Path("eval/test_set.txt").read_text().split()}
  numbers = [n for n in range(500) if n not in test_set and (IMAGES / f"{n}.jpg").exists()]
  random.seed(1)
  random.shuffle(numbers)
  val_count = max(1, len(numbers) // 10)  # 1 in 10 is for checking while it trains

  if OUTPUT.exists():
    shutil.rmtree(OUTPUT)  # start fresh, so old tiles don't mix in
  for group in ("train", "val"):
    (OUTPUT / "images" / group).mkdir(parents=True)
    (OUTPUT / "labels" / group).mkdir(parents=True)

  for done, number in enumerate(numbers, start=1):
    save_drawing(number, "val" if done <= val_count else "train")
    if done % 25 == 0:
      print(f"{done} of {len(numbers)} drawings")

  names = "\n".join(f"  {i}: {name}" for i, name in enumerate(CLASSES))
  (OUTPUT / "data.yaml").write_text(f"train: images/train\nval: images/val\nnames:\n{names}\n")
  shutil.make_archive("data/pid-symbols", "zip", OUTPUT)
  size = Path("data/pid-symbols.zip").stat().st_size / 1_000_000
  print(f"{len(numbers) - val_count} training drawings, {val_count} for checking")
  print(f"{len(CLASSES)} symbol types, saved to data/pid-symbols.zip ({size:.0f} MB)")
