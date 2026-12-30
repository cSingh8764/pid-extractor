import sys
import time
from PIL import Image

sys.path.append(".")  # lets Python find the src folder
from src.pipeline import read_tags
from list_tags import NOTES_START_X, get_tags
from score import not_flagged, score

number = sys.argv[1] if len(sys.argv) > 1 else "0"
image = Image.open(f"data/raw/image_2/{number}.jpg")

start = time.time()
tags = read_tags(image)
seconds = time.time() - start

# Leave out the notes, then split the tags into sure and unsure
tags = [tag for tag in tags if tag[1][0] < NOTES_START_X]
found = [(text, box) for text, box, status in tags if status == "ok"]
review = [(text, box) for text, box, status in tags if status == "review"]

correct = get_tags(number)
recall, precision, missed, wrong = score(found, correct)
print(f"drawing {number}: {len(correct)} real tags, {len(found)} found")
print(f"recall {recall:.3f}, precision {precision:.3f}, {seconds:.1f} seconds")
print("missed:", [text for text, box in missed])
print("wrong:", [text for text, box in wrong])
print("needs review:", [text for text, box in review])
print("missed without a flag:", [text for text, box in not_flagged(missed, review)])
