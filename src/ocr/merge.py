def share_covered(small, big):
  # How much of the small box is covered by the big one, from 0 to 1
  width = min(small[2], big[2]) - max(small[0], big[0])
  height = min(small[3], big[3]) - max(small[1], big[1])
  if width <= 0 or height <= 0:
    return 0
  area = (small[2] - small[0]) * (small[3] - small[1])
  return width * height / area


def merge(words):
  # Keeps one copy of each word. A word is (text, box).
  kept = []
  # Longest first, so a whole word is kept before a cut-off piece of it
  for text, box in sorted(words, key=lambda word: len(word[0]), reverse=True):
    is_copy = False
    for kept_text, kept_box in kept:
      if share_covered(box, kept_box) > 0.5:
        is_copy = True
        break
    if not is_copy:
      kept.append((text, box))
  return kept


if __name__ == "__main__":
  words = [("CD-26", (100, 0, 180, 50)),      # cut off by the edge of a tile
           ("CD-26701", (100, 0, 250, 50)),   # the whole word
           ("CD-26701", (102, 1, 251, 50)),   # the same word, from the next tile
           ("CD-26701", (900, 0, 1050, 50))]  # the same text somewhere else
  for text, box in merge(words):
    print(text, box)