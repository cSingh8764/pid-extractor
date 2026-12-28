import sys
import time
from PIL import Image

sys.path.append(".")  # lets Python find the src folder
from src.pipeline import read_drawing
from src.tags.join import join_tags
from src.tags.rules import check_tag
from list_tags import NOTES_START_X, get_tags
from score import score

number = sys.argv[1] if len(sys.argv) > 1 else "0"
image = Image.open(f"data/raw/image_2/{number}.jpg")

start = time.time()
words = join_tags(read_drawing(image))
seconds = time.time() - start

# Leave out the notes, then keep the words that look like a tag
words = [(text, box) for text, box in words if box[0] < NOTES_START_X]
found = [(text, box) for text, box in words if check_tag(text) == "ok"]
review = [text for text, box in words if check_tag(text) == "review"]

correct = get_tags(number)
recall, precision, missed, wrong = score(found, correct)
print(f"drawing {number}: {len(correct)} real tags, {len(found)} found")
print(f"recall {recall:.3f}, precision {precision:.3f}, {seconds:.1f} seconds")
print("missed:", [text for text, box in missed])
print("wrong:", [text for text, box in wrong])
print("needs review:", review)
