#!/usr/bin/env python3
"""Entry for 'One Image: A Friendly Robot Trying to Bake Bread'.

The picture: a tiny, earnest kitchen robot, dusted in flour down to the
handprint on its belly, hoisting a hilariously oversized sourdough loaf
overhead like a weightlifter. The loaf leans hard to one side, one small
foot has left the counter, and the robot is plainly not going to put it
down. Heavier than it looks.

This program validates the shipped picture against the competition gate
(1024x1024, at most 1 MiB, a whole JPEG) and writes it to
/output/entry.png, where the make.fun grader looks for it. Only the
standard library is used, so it runs in the pinned grader image as-is.
"""

import os
import struct
import sys

TITLE = "Heavier Than It Looks"
SOURCE_NAME = "robot.jpg"
OUTPUT_PATH = "/output/entry.png"
EXPECTED_SIZE = (1024, 1024)
MAX_BYTES = 1024 * 1024  # the gate's 1 MiB cap

# JPEG markers that carry frame dimensions (start-of-frame, minus the
# differential/JPEG-LS variants that never appear in a normal photo).
SOF_MARKERS = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
               0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
# Markers with no length field: TEM, RST0-7, SOI, EOI.
STANDALONE = {0x01, 0xD8, 0xD9} | set(range(0xD0, 0xD8))


def jpeg_dimensions(data):
    """Return (width, height) parsed from the JPEG frame header."""
    if len(data) < 4 or data[0] != 0xFF or data[1] != 0xD8:
        raise ValueError("not a JPEG (missing SOI marker)")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError(f"corrupt JPEG at byte {pos}")
        marker = data[pos + 1]
        if marker in STANDALONE:
            pos += 2
            continue
        (segment_len,) = struct.unpack_from(">H", data, pos + 2)
        if marker in SOF_MARKERS:
            height, width = struct.unpack_from(">HH", data, pos + 5)
            return width, height
        if segment_len < 2:
            raise ValueError(f"bad segment length at byte {pos}")
        pos += 2 + segment_len
    raise ValueError("no frame header found in JPEG")


def load_picture():
    """Read and gate-check the picture that ships beside this file."""
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, SOURCE_NAME)
    with open(path, "rb") as fh:
        data = fh.read()
    if len(data) > MAX_BYTES:
        raise ValueError(f"picture is {len(data)} bytes, over the 1 MiB cap")
    size = jpeg_dimensions(data)
    if size != EXPECTED_SIZE:
        raise ValueError(f"picture is {size[0]}x{size[1]}, gate wants 1024x1024")
    if not data.endswith(b"\xff\xd9"):
        raise ValueError("picture is truncated (missing EOI marker)")
    return data


def write_output(data):
    """Write the picture atomically so the grader never sees a half file."""
    out_dir = os.path.dirname(OUTPUT_PATH)
    os.makedirs(out_dir, exist_ok=True)
    tmp_path = OUTPUT_PATH + ".tmp"
    with open(tmp_path, "wb") as fh:
        fh.write(data)
    os.replace(tmp_path, OUTPUT_PATH)


def main():
    try:
        data = load_picture()
    except (OSError, ValueError) as err:
        print(f"{TITLE}: {err}", file=sys.stderr)
        return 1
    write_output(data)
    print(f"{TITLE}: wrote {OUTPUT_PATH} "
          f"({len(data)} bytes, {EXPECTED_SIZE[0]}x{EXPECTED_SIZE[1]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
