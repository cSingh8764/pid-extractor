import re

LETTERS = r"[A-Z]{2,4}"  # SDL or MSIV
CODE = r"[A-Z]{2,3}-\d{1,2}"  # RO-10 or LG-10
NUMBER = r"\d{2,6}[A-Z]?"  # 101 or 14089A


def clean(text):
  # Removes stray marks from the ends, so "306," becomes "306"
  return re.sub(r"^[^A-Z0-9]+|[^A-Z0-9\"]+$", "", text)


def is_directly_above(top_box, box):
  # True if top_box sits just above box and their middles line up
  height = box[3] - box[1]
  gap = box[1] - top_box[3]
  middle = (box[0] + box[2]) / 2
  top_middle = (top_box[0] + top_box[2]) / 2
  return abs(gap) < 0.6 * height and abs(middle - top_middle) < 0.8 * height


def box_around(boxes):
  # The smallest box that covers all of the given boxes
  return (min(b[0] for b in boxes), min(b[1] for b in boxes),
          max(b[2] for b in boxes), max(b[3] for b in boxes))


def find_above(word, words, pattern):
  # Returns the first word above this one that looks like the pattern
  for other in words:
    if re.fullmatch(pattern, other[0]) and is_directly_above(other[1], word[1]):
      return other
  return None


def join_tags(words):
  # Joins stacked words into one tag: SDL over 101 becomes SDL-101
  words = [(clean(text), box) for text, box in words]
  joined = []
  used = []
  for word in words:
    if not re.fullmatch(NUMBER, word[0]):
      continue
    # Every circle and square ends with a number, so start there and look up
    above = find_above(word, words, f"{LETTERS}|{CODE}")
    if above is None:
      continue
    parts = [above, word]
    if re.fullmatch(CODE, above[0]):
      # Squares have a third line on top: 771 over LG-10 over 433
      top = find_above(above, words, NUMBER)
      if top:
        parts.insert(0, top)
    joined.append(("-".join(p[0] for p in parts), box_around([p[1] for p in parts])))
    used += parts
  # Keep every word that wasn't joined into something
  return joined + [word for word in words if word not in used]


if __name__ == "__main__":
  words = [("SDL", (100, 100, 180, 140)), ("101", (102, 142, 178, 182)),
           ("771", (507, 100, 565, 130)), ("LG-10", (500, 135, 590, 163)),
           ("433", (508, 172, 566, 202)), ("CD-26701", (900, 100, 1050, 140))]
  for text, box in join_tags(words):
    print(text, box)
