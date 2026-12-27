from list_tags import get_tags
from score import score

correct = get_tags(0)
print("real tags:", len(correct))


def show(name, found):
  recall, precision, missed, wrong = score(found, correct)
  print(f"{name}: recall {recall:.3f}, precision {precision:.3f}, "
        f"missed {len(missed)}, wrong {len(wrong)}")


# 1. A perfect app
show("perfect", correct)

# 2. Leaves out 5 tags and misspells 3 others
found = correct[5:]
for i in range(3):
  text, box = found[i]
  found[i] = (text + "X", box)
show("mistakes", found)

# 3. Right text, but every box is 1000 pixels too far right
moved = [(text, (box[0] + 1000, box[1], box[2] + 1000, box[3])) for text, box in correct]
show("wrong place", moved)

# 4. Finds nothing at all
show("nothing", [])
