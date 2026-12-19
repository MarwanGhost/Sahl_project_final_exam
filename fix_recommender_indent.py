"""Fix the IndentationError in Backend/recommender.py (the app cannot start with it).

Run from the project root (the folder that contains Backend/):

    python fix_recommender_indent.py                  # only fixes the indentation
    python fix_recommender_indent.py --remove-debug   # also deletes the RECOMMENDATION DEBUG print block

Safe to run twice. No other file is touched.
"""
import os
import re
import sys

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Backend", "recommender.py")
if not os.path.exists(PATH):
    sys.exit("Run this from the project root (the folder that contains Backend/).")

with open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()
crlf = "\r\n" in text
s = text.replace("\r\n", "\n")

BAD = '''    if result["mode"] == "cold-start":
    items = (
        popular_or_recent(data, set(result["history"]), limit)
        if create_weights
        else []
    )
    else:
'''
GOOD = '''    if result["mode"] == "cold-start":
        items = (
            popular_or_recent(data, set(result["history"]), limit)
            if create_weights
            else []
        )
    else:
'''
if BAD in s:
    s = s.replace(BAD, GOOD, 1)
    print("Indentation fixed.")
elif GOOD in s:
    print("Indentation already correct.")
else:
    sys.exit("Could not find the broken block (file differs from expected). Nothing changed.")

if "--remove-debug" in sys.argv:
    s2, n = re.subn(r'\n+    print\("\\n===== RECOMMENDATION DEBUG =====".*?print\("=+\\n"\)\n+', "\n\n", s, count=1, flags=re.S)
    if n:
        s = s2
        print("Debug prints removed.")
    else:
        print("No debug block found (already removed).")

if crlf:
    s = s.replace("\n", "\r\n")
with open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(s)