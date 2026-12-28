import random
from pathlib import Path

OUTPUT = Path("eval/test_set.txt")

# Drawings already looked at while building, so they can't be used for the final test
SEEN = [0, 10, 50, 100, 170, 230, 300, 380, 490]

if OUTPUT.exists():
  raise SystemExit("The test set already exists. Changing it now would make the score unfair.")

unseen = [number for number in range(500) if number not in SEEN]
random.seed(1)  # so the same 50 are picked every time
chosen = sorted(random.sample(unseen, 50))

OUTPUT.write_text("\n".join(str(number) for number in chosen) + "\n")
print("set aside", len(chosen), "drawings")
