#!/usr/bin/env python3
"""Swap a new build of the tool into this folder.

    python tools/update-tool.py <path-to-new-html>

Copies the given file over pattern-studio.html and does nothing else.
Commit the change yourself afterwards.
"""
import os, shutil, sys

if len(sys.argv) != 2:
    sys.exit(__doc__)
src = os.path.abspath(sys.argv[1])
dst = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pattern-studio.html")
if not os.path.isfile(src):
    sys.exit("Not a file: " + src)
if os.path.normcase(src) == os.path.normcase(dst):
    sys.exit("That is already the file in this folder.")
with open(src, "rb") as f:
    head = f.read(2048).lower()
if b"<html" not in head and b"<!doctype html" not in head:
    sys.exit("This does not look like an HTML file: " + src)
size = os.path.getsize(src)
if size > 50 * 1024 * 1024:
    sys.exit("File is over 50 MB (%d bytes). Not copied." % size)
old = os.path.getsize(dst) if os.path.isfile(dst) else 0
shutil.copyfile(src, dst)
print("pattern-studio.html: %d bytes -> %d bytes" % (old, size))
