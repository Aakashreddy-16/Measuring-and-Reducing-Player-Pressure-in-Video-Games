"""Step 1: explore the dataset folder structure."""
import os

ROOT = "/home/claude/eSports_Sensors_Dataset"

# Walk every folder (skip git internals) and show how many files each holds
for dirpath, dirs, files in os.walk(ROOT):
    if ".git" in dirpath:
        continue
    depth = dirpath.replace(ROOT, "").count(os.sep)
    if depth > 3:          # keep output readable
        continue
    print("  " * depth + os.path.basename(dirpath) + "/", "->", len(files), "files")
    for f in files[:6]:
        print("  " * (depth + 1) + f)
