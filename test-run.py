#!/usr/bin/env python3
"""Proof harness: run main.py twice, verify byte-identical output.
Check: sha256 match, size <= 1 MiB, dimensions <= 1024x1024.
Print PASS/FAIL + sha256 + bytes.
"""

import hashlib
import os
import shutil
import struct
import sys
import tempfile
import importlib.util

def import_main_from_path(path):
    """Import main.py as a module from its path."""
    spec = importlib.util.spec_from_file_location("main", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def get_png_dimensions(path):
    """Read PNG dimensions from IHDR chunk."""
    with open(path, 'rb') as f:
        # Skip signature
        f.seek(8)
        # Read chunk length and type
        length = struct.unpack('>I', f.read(4))[0]
        chunk_type = f.read(4)
        if chunk_type != b'IHDR':
            raise ValueError("First chunk is not IHDR")
        # Read IHDR data (width, height follow)
        data = f.read(length)
        width, height = struct.unpack('>II', data[:8])
        return width, height

def sha256_file(path):
    """Return SHA256 hash of file."""
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            h.update(chunk)
    return h.hexdigest()

def file_size(path):
    """Return file size in bytes."""
    return os.path.getsize(path)

def run_test():
    """Run the test harness."""
    # Locate main.py
    script_dir = os.path.dirname(os.path.abspath(__file__))
    main_py = os.path.join(script_dir, 'main.py')
    
    if not os.path.exists(main_py):
        print(f"FAIL: {main_py} not found")
        return
    
    # Import main module
    try:
        main_mod = import_main_from_path(main_py)
    except Exception as e:
        print(f"FAIL: could not import main.py: {e}")
        return
    
    # Run twice in separate temp dirs
    dirs = []
    outputs = []
    
    for run_idx in range(2):
        tmpdir = tempfile.mkdtemp(prefix='news_test_run_')
        dirs.append(tmpdir)
        
        # Override workdir in module by calling render_entry directly with explicit output
        output_dir = os.path.join(tmpdir, 'output')
        out_path = main_mod.render_entry(output_dir)
        outputs.append(out_path)
    
    # Compare outputs
    try:
        # Check existence
        for i, p in enumerate(outputs):
            if not os.path.exists(p):
                print(f"FAIL: run {i+1} output missing: {p}")
                return
        
        # Read files
        data0 = open(outputs[0], 'rb').read()
        data1 = open(outputs[1], 'rb').read()
        
        # Byte-identical check
        if data0 != data1:
            print("FAIL: outputs differ (not byte-identical)")
            return
        
        # SHA256
        sha = sha256_file(outputs[0])
        
        # Size check (<= 1 MiB)
        size = file_size(outputs[0])
        if size > 1024 * 1024:
            print(f"FAIL: size {size} bytes exceeds 1 MiB")
            return
        
        # Dimensions check (<= 1024x1024)
        w, h = get_png_dimensions(outputs[0])
        if w > 1024 or h > 1024:
            print(f"FAIL: dimensions {w}x{h} exceed 1024x1024")
            return
        
        # Clean up
        for d in dirs:
            shutil.rmtree(d)
        
        # All checks passed
        print(f"PASS")
        print(f"sha256: {sha}")
        print(f"bytes: {size}")
        return
    
    except Exception as e:
        print(f"FAIL: {e}")
        # Clean up on error
        for d in dirs:
            shutil.rmtree(d, ignore_errors=True)
        return

if __name__ == '__main__':
    run_test()
