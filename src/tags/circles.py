import re
from PIL import Image

from src.ocr.merge import share_covered
from src.ocr.read import read_lines
from src.tags.join import LETTERS, NUMBER, clean

CIRCLES = ("circle", "circle_one_line", "circle_two_lines", "circle_in_square")
SIZE = 240  # every circle is enlarged to this many pixels before reading


def cut_lines(image, box):
  # Cuts out the two lines of text in a circle, letters and number, once wide and once tight.
  # The wide cut keeps long numbers whole. The tight one leaves out the edge of the circle.
  left, top, right, bottom = box
  width, height = right - left, bottom - top

  def cut(x1, y1, x2, y2):
    # Positions are shares of the circle: 0 is its left or top edge, 1 is the other edge
    part = (left + x1 * width, top + y1 * height, left + x2 * width, top + y2 * height)
    size = (round((x2 - x1) * SIZE), round((y2 - y1) * SIZE))
    return image.resize(size, Image.Resampling.BICUBIC, box=clip(part, image))

  return [cut(0.1, 0.14, 0.9, 0.475), cut(-0.03, 0.49, 1.03, 0.84),
          cut(0.18, 0.16, 0.82, 0.46), cut(0.03, 0.49, 0.97, 0.84)]


def clip(box, image):
  left, top, right, bottom = box
  return max(left, 0), max(top, 0), min(right, image.width), min(bottom, image.height)


def vote(readings):
  # Picks the text that at least two readings agree on. Returns (text, status).
  # A final B is often read as 8, so if one reading saw a B there, the 8s count as a B too.
  seen = [text for text in readings if text]
  seen = [text[:-1] + "B" if text[-1] == "8" and text[:-1] + "B" in seen else text for text in seen]
  best = max(seen, key=lambda text: (seen.count(text), len(text)))  # the longest one wins a tie
  if best.startswith("UT-"):
    return "LIT-" + best[3:], "review"  # L and I touching look like a U, so ask a person
  return best, "ok" if seen.count(best) >= 2 else "review"


def fix_last_letter(number):
  # Numbers have up to 6 digits and then a letter, so an 8 in 7th place is really a B
  return number[:6] + "B" if re.fullmatch(r"\d{6}8", number) else number


def make_tag(letters, number):
  # Puts the two lines together, or returns None if they don't look like a tag
  letters, number = clean(letters), fix_last_letter(clean(number))
  if re.fullmatch(LETTERS, letters) and re.fullmatch(NUMBER, number):
    return f"{letters}-{number}"
  return None


def check_circles(image, tags, symbols):
  # Reads every circle two more times, up close, and compares that with the first reading.
  # Tags are (text, box, status). Returns the same list, corrected.
  circles = [box for name, sure, box in symbols if name in CIRCLES]
  lines = read_lines([line for box in circles for line in cut_lines(image, box)])
  for i, circle in enumerate(circles):
    letters, number, tight_letters, tight_number = lines[i * 4:i * 4 + 4]
    wide, tight = make_tag(letters, number), make_tag(tight_letters, tight_number)

    inside = [tag for tag in tags if share_covered(tag[1], circle) > 0.6]
    good = [tag for tag in inside if tag[2] == "ok"]
    first, box = good[0][:2] if good else (None, circle)
    if first and not wide and not tight:
      continue  # nothing to compare with, such as a circle with three lines
    if first or wide or tight:
      text, status = vote([first, wide, tight])
    elif re.search(r"\d{2}", number):
      # There's a number in this circle, but no reading gave a tag
      text, status = f"{clean(letters)}-{clean(number)}", "review"
    else:
      continue  # words like STA or XXX, so there's no tag to miss
    tags = [tag for tag in tags if tag not in inside] + [(text, box, status)]
  return tags
