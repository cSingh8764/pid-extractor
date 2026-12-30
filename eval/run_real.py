import csv
import sys
import time
from pathlib import Path
from PIL import Image

sys.path.append(".")  # lets Python find the src folder
from src.pipeline import read_tags
from score import not_flagged, score

LABELS = Path("eval/real_labels")


def load_labels(number):
  # Reads the checked tags as a list of (text, box)
  tags = []
  with open(LABELS / f"{number}.csv", newline="") as file:
    for row in csv.DictReader(file):
      box = tuple(int(row[side]) for side in ("left", "top", "right", "bottom"))
      tags.append((row["tag"], box))
  return tags


total_real = total_found = total_right = total_silent = 0
for number in sys.argv[1:] or ["1", "2", "11"]:
  image = Image.open(f"data/raw/real/{number}.png").convert("RGB")
  start = time.time()
  tags = read_tags(image)
  seconds = time.time() - start

  found = [(text, box) for text, box, status in tags if status == "ok"]
  flagged = [(text, box) for text, box, status in tags if status == "review"]
  correct = load_labels(number)
  recall, precision, missed, wrong = score(found, correct)
  total_real += len(correct)
  total_found += len(found)
  total_right += len(correct) - len(missed)
  silent = not_flagged(missed, flagged)
  total_silent += len(silent)
  print(f"\nreal drawing {number}: {len(correct)} real tags, {len(found)} found")
  print(f"recall {recall:.3f}, precision {precision:.3f}, {seconds:.1f} seconds")
  print("missed:", [text for text, box in missed])
  print("wrong:", [text for text, box in wrong])
  print("flagged for review:", len(flagged), "| missed without a flag:", [text for text, box in silent])

print(f"\nTOTAL: {total_right} of {total_real} tags, "
      f"recall {total_right / total_real:.3f}, precision {total_right / total_found:.3f}")
print(f"missed without a flag: {total_silent}")
