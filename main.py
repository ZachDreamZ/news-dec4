#!/usr/bin/env python3
"""news-image-20261204, entry v2 - copy entry.png to output directory."""

import hashlib
import os
import sys

PNG_SIGNATURE = b'\x89PNG\r\n\x1a\n'


def main():
    # Parse command-line arguments
    import argparse
    parser = argparse.ArgumentParser(description='Copy entry.png to output directory')
    parser.add_argument('--shasum', action='store_true', help='Print SHA256 of written bytes')
    args = parser.parse_args()

    # Locate entry.png in the same directory as this script
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, 'entry.png')

    # Read the file bytes
    try:
        with open(src, 'rb') as f:
            data = f.read()
    except FileNotFoundError:
        print(f"Error: entry.png not found at {src}", file=sys.stderr)
        sys.exit(1)
    except IOError as e:
        print(f"Error reading entry.png: {e}", file=sys.stderr)
        sys.exit(1)

    # Validate PNG signature (first 8 bytes)
    if len(data) < 8 or data[:8] != PNG_SIGNATURE:
        print("Error: entry.png is not a valid PNG file", file=sys.stderr)
        sys.exit(1)

    # Validate IHDR dimensions (bytes 16..19 width, 20..23 height, big endian)
    if len(data) < 24:
        print("Error: entry.png is too small to contain IHDR", file=sys.stderr)
        sys.exit(1)

    width = int.from_bytes(data[16:20], 'big')
    height = int.from_bytes(data[20:24], 'big')

    if not (1 <= width <= 1024 and 1 <= height <= 1024):
        print(f"Error: Invalid dimensions {width}x{height}. Must be 1..1024.", file=sys.stderr)
        sys.exit(1)

    # Validate file size (at most 1 MiB)
    if len(data) > 1_048_576:
        print(f"Error: File size {len(data)} exceeds 1 MiB limit", file=sys.stderr)
        sys.exit(1)

    # Choose output directory
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR')
    if not out_dir:
        out_dir = os.path.join(os.getcwd(), 'output')

    # Create output directory
    os.makedirs(out_dir, exist_ok=True)

    # Write output file
    out_path = os.path.join(out_dir, 'entry.png')
    with open(out_path, 'wb') as f:
        f.write(data)

    # Print success message
    if args.shasum:
        sha256 = hashlib.sha256(data).hexdigest()
        print(f"{out_path} {len(data)} {sha256}")
    else:
        print(f"{out_path} {len(data)}")
    sys.exit(0)


if __name__ == '__main__':
    main()
