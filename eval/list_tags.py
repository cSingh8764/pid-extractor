import re
from pathlib import Path
import numpy as np

FOLDER = Path("data/raw/DigitizePID_Dataset/0")
OUTPUT = Path("data/tags_0.txt")

NOTES_START_X = 5650  # the notes and title block are right of this (drawing 0 only)
FIRST_CIRCLE_CLASS = 26  # symbol classes 26 to 32 are the circles and squares

words = np.load(FOLDER / "0_words.npy", allow_pickle=True)
symbols = np.load(FOLDER / "0_symbols.npy", allow_pickle=True)


def middle(box):
  x1, y1, x2, y2 = box
  return (x1 + x2) / 2, (y1 + y2) / 2


def is_inside(point, box):
  x, y = point
  x1, y1, x2, y2 = box
  return min(x1, x2) <= x <= max(x1, x2) and min(y1, y2) <= y <= max(y1, y2)


# 1. Drop the empty entries, the notes and the title block
words = [w for w in words if w[2] != "" and w[1][0] < NOTES_START_X]

# 2. Join the words inside each circle or square, top to bottom
instruments = []
used = set()
for symbol_id, symbol_box, symbol_class in symbols:
  if int(symbol_class) < FIRST_CIRCLE_CLASS:
    continue
  parts = [w for w in words if is_inside(middle(w[1]), symbol_box)]
  parts.sort(key=lambda w: middle(w[1])[1])
  used.update(w[0] for w in parts)
  instruments.append("-".join(w[2] for w in parts))

# 3. Sort the remaining words by what they look like
valves, pipes, ignored = [], [], []
for word_id, box, text, flag in words:
  if word_id in used:
    continue
  if re.fullmatch(r"[A-Z]+(-\d+)+", text):  # CD-26701 or ERV-8-20
    valves.append(text)
  elif re.fullmatch(r'\d+"-[A-Z]+-\d+', text):  # 5"-EK-2648
    pipes.append(text)
  else:
    ignored.append(text)

# STA has no number, so it doesn't identify a specific item
ignored += [t for t in instruments if t == "STA"]
instruments = [t for t in instruments if t != "STA"]

# 4. Save the list
lines = []
for title, tags in [("INSTRUMENTS", instruments), ("VALVES AND EQUIPMENT", valves),
                    ("PIPES", pipes), ("IGNORED", ignored)]:
  lines.append(f"{title} ({len(tags)})")
  lines += sorted(tags)
  lines.append("")

OUTPUT.write_text("\n".join(lines), encoding="utf-8")
print("graded tags:", len(instruments) + len(valves) + len(pipes))
print("saved to", OUTPUT)
