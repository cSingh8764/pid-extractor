import re
import sys
from pathlib import Path
import numpy as np

DATASET = Path("data/raw/DigitizePID_Dataset")
NOTES_START_X = 5650  # the notes and title block are right of this
FIRST_CIRCLE_CLASS = 26  # symbol classes 26 to 32 are the circles and squares

VALVE = r"[A-Z]+(-\d+)+"  # CD-26701 or ERV-8-20
PIPE = r'\d+"-[A-Z]+-\d+'  # 5"-EK-2648


def tidy(box):
  # Some boxes list the bottom before the top, so sort them
  x1, y1, x2, y2 = box
  return min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)


def middle(box):
  left, top, right, bottom = box
  return (left + right) / 2, (top + bottom) / 2


def is_inside(point, box):
  x, y = point
  left, top, right, bottom = box
  return left <= x <= right and top <= y <= bottom


def box_around(boxes):
  # The smallest box that covers all of the given boxes
  return (min(b[0] for b in boxes), min(b[1] for b in boxes),
          max(b[2] for b in boxes), max(b[3] for b in boxes))


def get_groups(number):
  # Returns the tags of one drawing in four groups. Each tag is (text, box).
  folder = DATASET / str(number)
  words = np.load(folder / f"{number}_words.npy", allow_pickle=True)
  symbols = np.load(folder / f"{number}_symbols.npy", allow_pickle=True)
  groups = {"INSTRUMENTS": [], "VALVES AND EQUIPMENT": [], "PIPES": [], "IGNORED": []}

  # 1. Drop the empty entries, the notes and the title block
  words = [(w[0], w[2], tidy(w[1])) for w in words
           if w[2] != "" and w[1][0] < NOTES_START_X]

  # 2. Join the words inside each circle or square, top to bottom
  used = set()
  for symbol_id, symbol_box, symbol_class in symbols:
    if int(symbol_class) < FIRST_CIRCLE_CLASS:
      continue
    parts = [w for w in words if is_inside(middle(w[2]), tidy(symbol_box))]
    if not parts:
      continue
    parts.sort(key=lambda w: middle(w[2])[1])
    used.update(w[0] for w in parts)
    text = "-".join(w[1] for w in parts)
    # STA has no number, so it doesn't identify a specific item
    group = "IGNORED" if text == "STA" else "INSTRUMENTS"
    groups[group].append((text, box_around([w[2] for w in parts])))

  # 3. Sort the remaining words by what they look like
  for word_id, text, box in words:
    if word_id in used:
      continue
    if re.fullmatch(VALVE, text):
      groups["VALVES AND EQUIPMENT"].append((text, box))
    elif re.fullmatch(PIPE, text):
      groups["PIPES"].append((text, box))
    else:
      groups["IGNORED"].append((text, box))
  return groups


def get_tags(number):
  # Returns only the tags we grade, as one list of (text, box)
  groups = get_groups(number)
  return groups["INSTRUMENTS"] + groups["VALVES AND EQUIPMENT"] + groups["PIPES"]


if __name__ == "__main__":
  number = sys.argv[1] if len(sys.argv) > 1 else "0"
  lines = []
  for title, tags in get_groups(number).items():
    lines.append(f"{title} ({len(tags)})")
    lines += sorted(text for text, box in tags)
    lines.append("")
  output = Path(f"data/tags_{number}.txt")
  output.write_text("\n".join(lines), encoding="utf-8")
  print("graded tags:", len(get_tags(number)))
  print("saved to", output)
