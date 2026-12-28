from pathlib import Path
from remotezip import RemoteZip

URL = "https://zenodo.org/records/14803338/files/PID2Graph.zip?download=1"
OUTPUT = Path("data/raw/real")
PICTURES = (".png", ".jpg", ".jpeg", ".tif", ".tiff")
LIMIT_MB = 500  # stop if the files are bigger than expected


def is_wanted(name):
  # Only whole OPEN100 drawings, not the versions cut into patches
  name = name.lower()
  return "open100" in name and "patch" not in name and name.endswith(PICTURES)


# RemoteZip reads the zip's table of contents without downloading the zip
with RemoteZip(URL, support_suffix_range=False) as archive:
  files = archive.infolist()
  wanted = [f for f in files if is_wanted(f.filename)]
  size_mb = sum(f.compress_size for f in wanted) / 1_000_000
  print("files in the zip:", len(files))
  print(f"real drawings: {len(wanted)}, {size_mb:.0f} MB")

  if not wanted or size_mb > LIMIT_MB:
    print("That isn't what we expected, so nothing was downloaded. Folders in the zip:")
    for folder in sorted({"/".join(f.filename.split("/")[:-1]) for f in files})[:40]:
      print(" ", folder)
    raise SystemExit

  OUTPUT.mkdir(parents=True, exist_ok=True)
  for f in wanted:
    path = OUTPUT / Path(f.filename).name
    path.write_bytes(archive.read(f))
    print("saved", path)
