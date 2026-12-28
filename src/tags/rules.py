import re

CIRCLE_OR_VALVE = r"[A-Z]+(-\d+)+"  # SDL-101, RO-10-653 or CD-26701
REAL_CIRCLE = r"[A-Z]{2,4}-\d{3,6}[A-Z]"  # TE-14089A
EQUIPMENT = r"[A-Z]{2,4}-[A-Z]{2,4}-\d{3}[A-Z]?"  # MSS-XSS-140
SQUARE = r"\d+-[A-Z]+-\d+-\d+"  # 771-LG-10-433
PIPE = r'\d+"-[A-Z]+-\d+'  # 5"-EK-2648
REAL_PIPE = r"(SIZE|SPEC)-[A-Z]{2,4}-\d{3}[A-Z0-9]{3,4}-SPEC-[A-Z]{2}-[A-Z]"  # SIZE-MSS-140076-SPEC-HC-X

TAG = "|".join([CIRCLE_OR_VALVE, REAL_CIRCLE, EQUIPMENT, SQUARE, PIPE, REAL_PIPE])


def check_tag(text):
  # Sorts a word into "ok", "review" or "not a tag"
  if re.fullmatch(TAG, text):
    return "ok"
  # Letters, a dash and a number together look like a tag that was misread
  if re.search(r"[A-Z]", text) and "-" in text and re.search(r"\d", text):
    return "review"
  return "not a tag"


if __name__ == "__main__":
  for text in ["SDL-101", "771-LG-10-433", '5"-EK-2648', "CD-267O1", "NOTES", '12"']:
    print(text, "->", check_tag(text))
