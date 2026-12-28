import re

CIRCLE_OR_VALVE = r"[A-Z]+(-\d+)+"  # SDL-101, RO-10-653 or CD-26701
SQUARE = r"\d+-[A-Z]+-\d+-\d+"  # 771-LG-10-433
PIPE = r'\d+"-[A-Z]+-\d+'  # 5"-EK-2648


def check_tag(text):
  # Sorts a word into "ok", "review" or "not a tag"
  if re.fullmatch(f"{CIRCLE_OR_VALVE}|{SQUARE}|{PIPE}", text):
    return "ok"
  # Letters, a dash and a number together look like a tag that was misread
  if re.search(r"[A-Z]", text) and "-" in text and re.search(r"\d", text):
    return "review"
  return "not a tag"


if __name__ == "__main__":
  for text in ["SDL-101", "771-LG-10-433", '5"-EK-2648', "CD-267O1", "NOTES", '12"']:
    print(text, "->", check_tag(text))
