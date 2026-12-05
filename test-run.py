#!/usr/bin/env python3
"""Test runner for news-image-20261204 entry v2."""

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile


def sha256_file(path):
    """Return SHA256 hash of a file."""
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while chunk := f.read(8192):
            h.update(chunk)
    return h.hexdigest()


def file_size(path):
    """Return file size in bytes."""
    return os.path.getsize(path)


def is_valid_png(path):
    """Check if file has valid PNG signature and IHDR."""
    with open(path, 'rb') as f:
        header = f.read(24)
    if len(header) < 24:
        return False
    if header[:8] != b'\x89PNG\r\n\x1a\n':
        return False
    width = int.from_bytes(header[16:20], 'big')
    height = int.from_bytes(header[20:24], 'big')
    if not (1 <= width <= 1024 and 1 <= height <= 1024):
        return False
    return True


def main():
    repo_root = os.path.dirname(os.path.abspath(__file__))
    main_py = os.path.join(repo_root, 'main.py')
    entry_png = os.path.join(repo_root, 'entry.png')

    # Verify entry.png exists
    if not os.path.isfile(entry_png):
        print(f"FAIL: entry.png not found at {entry_png}")
        sys.exit(1)

    # Read reference entry.png
    with open(entry_png, 'rb') as f:
        reference_data = f.read()

    reference_sha256 = sha256_file(entry_png)
    reference_size = file_size(entry_png)

    # Validate reference entry.png
    if not is_valid_png(entry_png):
        print(f"FAIL: reference entry.png is not a valid PNG")
        sys.exit(1)

    # Run twice with separate temp directories
    dirs = []
    files = []
    for i in range(2):
        tmp_dir = tempfile.mkdtemp()
        dirs.append(tmp_dir)
        out_dir = os.path.join(tmp_dir, 'output')
        env = os.environ.copy()
        env['MAKEFUN_OUTPUT_DIR'] = out_dir
        env['PYTHONPATH'] = repo_root

        # Run main.py
        result = subprocess.run(
            [sys.executable, main_py],
            env=env,
            capture_output=True,
            text=True,
            cwd=repo_root
        )

        if result.returncode != 0:
            print(f"FAIL: run {i+1} failed with exit code {result.returncode}")
            print(result.stderr, file=sys.stderr)
            for d in dirs:
                shutil.rmtree(d)
            sys.exit(1)

        out_path = os.path.join(out_dir, 'entry.png')
        if not os.path.isfile(out_path):
            print(f"FAIL: run {i+1} did not produce entry.png")
            for d in dirs:
                shutil.rmtree(d)
            sys.exit(1)

        files.append(out_path)

    # Compare both outputs
    with open(files[0], 'rb') as f:
        run1_data = f.read()
    with open(files[1], 'rb') as f:
        run2_data = f.read()

    if run1_data != run2_data:
        print(f"FAIL: outputs differ between runs")
        for d in dirs:
            shutil.rmtree(d)
        sys.exit(1)

    # Verify outputs match entry.png
    if run1_data != reference_data:
        print(f"FAIL: outputs do not match entry.png")
        for d in dirs:
            shutil.rmtree(d)
        sys.exit(1)

    # Verify PNG validity
    if not is_valid_png(files[0]):
        print(f"FAIL: output is not a valid PNG")
        for d in dirs:
            shutil.rmtree(d)
        sys.exit(1)

    # Verify dimensions
    with open(files[0], 'rb') as f:
        header = f.read(24)
    width = int.from_bytes(header[16:20], 'big')
    height = int.from_bytes(header[20:24], 'big')
    if width != 1024 or height != 1024:
        print(f"FAIL: output dimensions are {width}x{height}, expected 1024x1024")
        for d in dirs:
            shutil.rmtree(d)
        sys.exit(1)

    # Verify size (at most 1 MiB)
    if len(run1_data) > 1_048_576:
        print(f"FAIL: output size {len(run1_data)} exceeds 1 MiB")
        for d in dirs:
            shutil.rmtree(d)
        sys.exit(1)

    # Cleanup temp directories
    for d in dirs:
        shutil.rmtree(d)

    # Test --shasum flag
    tmp_dir = tempfile.mkdtemp()
    out_dir = os.path.join(tmp_dir, 'output')
    env = os.environ.copy()
    env['MAKEFUN_OUTPUT_DIR'] = out_dir
    env['PYTHONPATH'] = repo_root

    # Run main.py with --shasum
    result = subprocess.run(
        [sys.executable, main_py, '--shasum'],
        env=env,
        capture_output=True,
        text=True,
        cwd=repo_root
    )

    if result.returncode != 0:
        print(f"FAIL: --shasum run failed with exit code {result.returncode}")
        print(result.stderr, file=sys.stderr)
        shutil.rmtree(tmp_dir)
        sys.exit(1)

    # Parse --shasum output
    parts = result.stdout.strip().split()
    if len(parts) != 3:
        print(f"FAIL: --shasum output format incorrect: {result.stdout}")
        shutil.rmtree(tmp_dir)
        sys.exit(1)

    shasum_out_path = parts[0]
    shasum_size = parts[1]
    shasum_digest = parts[2]

    expected_shasum = sha256_file(entry_png)
    if shasum_digest != expected_shasum:
        print(f"FAIL: --shasum digest mismatch. Expected {expected_shasum}, got {shasum_digest}")
        shutil.rmtree(tmp_dir)
        sys.exit(1)

    if shasum_size != str(reference_size):
        print(f"FAIL: --shasum size mismatch. Expected {reference_size}, got {shasum_size}")
        shutil.rmtree(tmp_dir)
        sys.exit(1)

    if shasum_out_path != os.path.join(out_dir, 'entry.png'):
        print(f"FAIL: --shasum output path mismatch. Expected {os.path.join(out_dir, 'entry.png')}, got {shasum_out_path}")
        shutil.rmtree(tmp_dir)
        sys.exit(1)

    # Cleanup temp directory for --shasum test
    shutil.rmtree(tmp_dir)

    # Success
    print(f"PASS {reference_sha256} {reference_size}")
    sys.exit(0)


if __name__ == '__main__':
    main()
