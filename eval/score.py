def overlap(a, b):
  # The shared area starts at the larger left edge and ends at the smaller right edge
  shared_width = min(a[2], b[2]) - max(a[0], b[0])
  shared_height = min(a[3], b[3]) - max(a[1], b[1]) 

  if shared_width <= 0 or shared_height <= 0:
    return 0  # the boxes don't touch

  shared = shared_width * shared_height
  area_a = (a[2] - a[0]) * (a[3] - a[1])
  area_b = (b[2] - b[0]) * (b[3] - b[1])
  return shared / (area_a + area_b - shared)


def score(found, correct):
  missed = list(correct)  # every real tag starts as missed
  wrong = []
  right = 0

  for text, box in found:
    match = None
    for tag in missed:  # tag[0] is its text, tag[1] is its box
      if text == tag[0] and overlap(box, tag[1]) >= 0.3:
        match = tag
        break
    if match:
      right += 1
      missed.remove(match)  # so it can't be counted twice
    else:
      wrong.append((text, box))

  recall = right / len(correct)
  precision = right / len(found) if found else 0 
  return recall, precision, missed, wrong


def not_flagged(missed, flagged):
  # The missed tags that nobody would notice, because the app didn't flag that spot
  return [tag for tag in missed if not any(overlap(tag[1], box) > 0.2 for text, box in flagged)]


if __name__ == "__main__":
  # A made-up drawing with 4 real tags, where the app found 3
  correct = [("SDL-101", (0, 0, 100, 50)), ("CD-26701", (200, 0, 300, 50)),
             ("GLR-193", (400, 0, 500, 50)), ("AB-38116", (600, 0, 700, 50))]
  found = [("SDL-101", (10, 0, 110, 50)), ("CD-267O1", (200, 0, 300, 50)),
           ("GLR-193", (400, 0, 500, 50))]

  print("half shifted:", round(overlap((0, 0, 100, 50), (50, 0, 150, 50)), 2))
  recall, precision, missed, wrong = score(found, correct)
  print("recall:", round(recall, 2))
  print("precision:", round(precision, 2))
  print("missed:", [text for text, box in missed])
  print("wrong:", [text for text, box in wrong])