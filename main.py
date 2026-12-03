#!/usr/bin/env python3
"""Sum up 3 December's world news in one image: copy the poster to /output/entry.png."""
import hashlib
import os
import shutil
import sys

SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
DEST = "/output/entry.png"

# The bounty gate: /output/entry.png must be a whole PNG or JPEG,
# at most 1 MiB (1,048,576 bytes) and at most 1024 by 1024 pixels.
MAX_BYTES = 1048576
MAX_DIM = 1024
JPEG_MAGIC = b"\xff\xd8\xff"

# SOF markers that carry width/height (0xC4 DHT, 0xC8 JPG, 0xCC DAC excluded).
SOF_MARKERS = frozenset(
    [0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
     0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF]
)


def jpeg_dimensions(data):
    """Return (width, height) parsed from the first SOF marker, stdlib only."""
    if not data.startswith(JPEG_MAGIC):
        raise ValueError("entry image is not a JPEG file")
    i = 2
    n = len(data)
    while i + 1 < n:
        if data[i] != 0xFF:
            raise ValueError("corrupt JPEG: expected a marker")
        marker = data[i + 1]
        while marker == 0xFF:  # skip padding bytes
            i += 1
            marker = data[i + 1]
        if marker == 0xD9:  # EOI
            break
        if marker == 0x01 or 0xD0 <= marker <= 0xD7:  # TEM / RSTn: no length
            i += 2
            continue
        if marker == 0xDA:  # SOS: scan data follows, SOF must precede it
            raise ValueError("corrupt JPEG: no SOF marker before scan data")
        if i + 4 > n:
            raise ValueError("corrupt JPEG: truncated segment")
        seg_len = (data[i + 2] << 8) | data[i + 3]
        if seg_len < 2 or i + 2 + seg_len > n:
            raise ValueError("corrupt JPEG: bad segment length")
        if marker in SOF_MARKERS:
            if seg_len < 7:
                raise ValueError("corrupt JPEG: short SOF segment")
            height = (data[i + 5] << 8) | data[i + 6]
            width = (data[i + 7] << 8) | data[i + 8]
            return width, height
        i += 2 + seg_len
    raise ValueError("corrupt JPEG: no SOF marker found")


def main():
    try:
        with open(SOURCE, "rb") as f:
            data = f.read()
    except OSError as e:
        sys.exit("error: cannot read entry.png: %s" % e)
    if len(data) > MAX_BYTES:
        sys.exit("error: entry image is over the 1 MiB limit (%d bytes)" % len(data))
    try:
        width, height = jpeg_dimensions(data)
    except ValueError as e:
        sys.exit("error: %s" % e)
    if width > MAX_DIM or height > MAX_DIM:
        sys.exit("error: entry image is %dx%d, over the 1024x1024 limit"
                 % (width, height))
    os.makedirs(os.path.dirname(DEST), exist_ok=True)
    shutil.copyfile(SOURCE, DEST)
    with open(DEST, "rb") as f:
        copied = f.read()
    if hashlib.sha256(copied).hexdigest() != hashlib.sha256(data).hexdigest():
        sys.exit("error: /output/entry.png differs from entry.png after copy")


if __name__ == "__main__":
    main()
