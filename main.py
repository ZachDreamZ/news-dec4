#!/usr/bin/env python3
"""NEWS-IMAGE entry for 4 December 2026.
Render one PNG summarizing the day's world news in a fixed, deterministic layout.
Python 3.13, stdlib only (zlib, struct, os, sys, hashlib). No network, no third-party packages.
"""

import os
import sys
import zlib
import struct
import hashlib

# --- PNG CONSTANTS ---
PNG_SIGNATURE = bytes([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A])
ZLIB_COMPRESS_LEVEL = 9

# --- CRC32 TABLE (zlib polynomial 0xEDB88320) ---
_crc32_table = None

def _init_crc32_table():
    global _crc32_table
    if _crc32_table is not None:
        return
    _crc32_table = []
    for i in range(256):
        crc = i
        for _ in range(8):
            if crc & 1:
                crc = (crc >> 1) ^ 0xEDB88320
            else:
                crc >>= 1
        _crc32_table.append(crc)

def crc32(data, crc=0xFFFFFFFF):
    """Standard CRC32 with zlib polynomial."""
    _init_crc32_table()
    for b in data:
        crc = (_crc32_table[(crc ^ b) & 0xFF] ^ (crc >> 8)) & 0xFFFFFFFF
    return crc ^ 0xFFFFFFFF

def make_chunk(chunk_type, data):
    """Build a PNG chunk: length (4BE) + type (4) + data + crc32 (4BE)."""
    length = struct.pack('>I', len(data))
    crc = struct.pack('>I', crc32(chunk_type + data))
    return length + chunk_type + data + crc

def make_ihdr(width, height):
    """Build IHDR chunk."""
    data = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
    return make_chunk(b'IHDR', data)

def make_idat(raw_data):
    """Build IDAT chunk with zlib compressed data."""
    compressed = zlib.compress(raw_data, ZLIB_COMPRESS_LEVEL)
    return make_chunk(b'IDAT', compressed)

def make_iend():
    """Build IEND chunk."""
    return make_chunk(b'IEND', b'')

def write_png(path, width, height, pixels):
    """Write a PNG file (8-bit RGB)."""
    # pixels: list of rows, each row is bytes of RGB values
    raw_scanlines = b''
    for row in pixels:
        raw_scanlines += b'\x00' + row
    with open(path, 'wb') as f:
        f.write(PNG_SIGNATURE)
        f.write(make_ihdr(width, height))
        f.write(make_idat(raw_scanlines))
        f.write(make_iend())


# --- 5x7 BITMAP FONT ---
# Each glyph is 7 rows of 5-bit patterns (bit=1 is ink). Cover A-Z 0-9 and .,:;!?-'()&/%+#
# We'll map characters to row bytes (LSB right, MSB left or vice versa - define consistently)
# Let's encode each row as an int where bit 0 is leftmost column

FONT_DATA = {
    'A': [0x1C, 0x22, 0x22, 0x3E, 0x22, 0x22, 0x22],
    'B': [0x3C, 0x22, 0x22, 0x3C, 0x22, 0x22, 0x3C],
    'C': [0x1E, 0x22, 0x22, 0x22, 0x22, 0x22, 0x1E],
    'D': [0x3C, 0x22, 0x22, 0x22, 0x22, 0x22, 0x3C],
    'E': [0x3E, 0x22, 0x22, 0x3E, 0x22, 0x22, 0x3E],
    'F': [0x3E, 0x22, 0x22, 0x3E, 0x22, 0x22, 0x22],
    'G': [0x1E, 0x22, 0x22, 0x2A, 0x2A, 0x2A, 0x1C],
    'H': [0x22, 0x22, 0x22, 0x3E, 0x22, 0x22, 0x22],
    'I': [0x1C, 0x14, 0x14, 0x14, 0x14, 0x14, 0x1C],
    'J': [0x0E, 0x08, 0x08, 0x08, 0x08, 0x28, 0x1C],
    'K': [0x22, 0x24, 0x28, 0x30, 0x28, 0x24, 0x22],
    'L': [0x22, 0x22, 0x22, 0x22, 0x22, 0x22, 0x3E],
    'M': [0x22, 0x36, 0x36, 0x2A, 0x22, 0x22, 0x22],
    'N': [0x22, 0x22, 0x32, 0x3A, 0x2E, 0x26, 0x22],
    'O': [0x1C, 0x22, 0x22, 0x22, 0x22, 0x22, 0x1C],
    'P': [0x3C, 0x22, 0x22, 0x3C, 0x22, 0x22, 0x22],
    'Q': [0x1C, 0x22, 0x22, 0x22, 0x26, 0x2A, 0x1C],
    'R': [0x3C, 0x22, 0x22, 0x3C, 0x28, 0x24, 0x22],
    'S': [0x1E, 0x22, 0x22, 0x1E, 0x02, 0x02, 0x3C],
    'T': [0x1C, 0x14, 0x14, 0x14, 0x14, 0x14, 0x1C],
    'U': [0x22, 0x22, 0x22, 0x22, 0x22, 0x22, 0x1E],
    'V': [0x22, 0x22, 0x22, 0x22, 0x22, 0x14, 0x08],
    'W': [0x22, 0x22, 0x22, 0x2A, 0x2A, 0x36, 0x22],
    'X': [0x22, 0x22, 0x14, 0x08, 0x14, 0x22, 0x22],
    'Y': [0x1C, 0x14, 0x14, 0x08, 0x08, 0x08, 0x08],
    'Z': [0x3E, 0x04, 0x08, 0x10, 0x20, 0x3E, 0x00],
    '0': [0x1C, 0x22, 0x2A, 0x32, 0x22, 0x1C, 0x00],
    '1': [0x08, 0x18, 0x08, 0x08, 0x08, 0x1C, 0x00],
    '2': [0x1C, 0x22, 0x04, 0x08, 0x10, 0x3E, 0x00],
    '3': [0x1C, 0x22, 0x04, 0x1C, 0x04, 0x22, 0x1C],
    '4': [0x1C, 0x22, 0x22, 0x3E, 0x02, 0x02, 0x02],
    '5': [0x3E, 0x20, 0x3E, 0x04, 0x04, 0x22, 0x1C],
    '6': [0x1C, 0x22, 0x20, 0x3C, 0x22, 0x22, 0x1C],
    '7': [0x3E, 0x04, 0x08, 0x10, 0x20, 0x20, 0x20],
    '8': [0x1C, 0x22, 0x22, 0x1C, 0x22, 0x22, 0x1C],
    '9': [0x1C, 0x22, 0x22, 0x1E, 0x04, 0x08, 0x1C],
    '.': [0x00, 0x00, 0x00, 0x00, 0x00, 0x08, 0x08],
    ',': [0x00, 0x00, 0x00, 0x00, 0x00, 0x0C, 0x0C],
    ':': [0x00, 0x08, 0x08, 0x00, 0x08, 0x08, 0x00],
    ';': [0x00, 0x08, 0x08, 0x00, 0x0C, 0x08, 0x0C],
    '!': [0x08, 0x08, 0x08, 0x08, 0x08, 0x00, 0x08],
    '?': [0x1C, 0x22, 0x04, 0x08, 0x10, 0x00, 0x10],
    '-': [0x00, 0x00, 0x00, 0x1C, 0x00, 0x00, 0x00],
    "'": [0x08, 0x08, 0x10, 0x00, 0x00, 0x00, 0x00],
    '(': [0x04, 0x08, 0x10, 0x10, 0x10, 0x08, 0x04],
    ')': [0x10, 0x08, 0x04, 0x04, 0x04, 0x08, 0x10],
    '&': [0x0C, 0x12, 0x0C, 0x12, 0x1C, 0x02, 0x1C],
    '/': [0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80],
    '%': [0x42, 0x42, 0x44, 0x28, 0x10, 0x24, 0x42],
    '+': [0x00, 0x08, 0x08, 0x3E, 0x08, 0x08, 0x00],
    '#': [0x00, 0x14, 0x3E, 0x14, 0x3E, 0x14, 0x00],
    '@': [0x1C, 0x22, 0x2A, 0x3A, 0x22, 0x1E, 0x00],
    ' ': [0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00],
}


# --- PALETTE & COLORS ---
# Accent colors for items (one per item, cycled)
ACCENT_COLORS = [
    (220, 53, 69),    # red
    (79, 129, 192),   # blue
    (46, 125, 50),    # green
    (245, 166, 35),   # orange
    (153, 102, 204),  # purple
    (0, 171, 169),    # teal
    (243, 156, 17),   # amber
]

HEADER_BG = (33, 37, 41)      # dark
HEADER_TEXT = (248, 249, 250) # light
SUBTITLE_TEXT = (173, 181, 189)
FOOTER_TEXT = (173, 181, 189)
SEP_COLOR = (68, 71, 75)      # thin separator

# --- NEWS ITEMS (verbatim from spec) ---
HEADLINES = [
    "Russian nuclear center blast kills 5, officials say",
    "Democrats hit 260 House seats after MN recount",
    "Bolton gets 6 months for classified-documents case",
    "Judge OKs Kennedy Center 2-year closure for repairs",
    "Poland warns of action in Ukrainian airspace",
    "2nd US judge blocks Trump's triumphal arch plan",
    "Tanker hits mine in Strait of Hormuz",
]

# --- RENDERING HELPERS ---
def blit_char(canvas, canvas_width, x, y, char, color, scale):
    """Blit a single character (5x7) onto canvas at (x,y) with given scale."""
    if char not in FONT_DATA:
        # Use space if not in font
        char = ' '
    glyph = FONT_DATA[char]
    for row_idx, row_val in enumerate(glyph):
        for col_idx in range(5):
            if row_val & (1 << (4 - col_idx)):  # bit set -> draw
                # Fill scale x scale block
                for dy in range(scale):
                    for dx in range(scale):
                        px = x + col_idx * scale + dx
                        py = y + row_idx * scale + dy
                        if 0 <= px < canvas_width:
                            idx = (py * canvas_width + px) * 3
                            canvas[idx] = color[0]
                            canvas[idx + 1] = color[1]
                            canvas[idx + 2] = color[2]

def blit_text(canvas, canvas_width, x, y, text, color, scale):
    """Blit text (uppercase only) onto canvas."""
    for ch in text:
        if ch == ' ':
            x += 4 * scale  # space width approx 4 cols
        else:
            blit_char(canvas, canvas_width, x, y, ch.upper(), color, scale)
            x += 6 * scale  # character width approx 6 cols

def wrap_text(text, max_chars_per_line):
    """Wrap text to max_chars_per_line, returning list of lines."""
    words = text.split()
    if not words:
        return ['']
    lines = []
    current = words[0]
    for w in words[1:]:
        if len(current) + 1 + len(w) <= max_chars_per_line:
            current += ' ' + w
        else:
            lines.append(current)
            current = w
    lines.append(current)
    return lines

def render_entry(output_dir):
    """Render the entry.png file."""
    # Canvas size (must be <= 1024x1024)
    canvas_w = 880
    canvas_h = 960
    
    # Scale for font (2x gives ~10x14 per char, fits well)
    scale = 2
    
    # Create canvas (bytearray of RGB bytes)
    canvas = bytearray(canvas_w * canvas_h * 3)
    
    # Fill background (near-white)
    bg = (250, 250, 250)
    for i in range(0, len(canvas), 3):
        canvas[i] = bg[0]
        canvas[i + 1] = bg[1]
        canvas[i + 2] = bg[2]
    
    y = 40
    
    # Header band (filled rect)
    header_top = y
    header_h = 60
    # Draw dark filled rect for header
    for py in range(header_top, header_top + header_h):
        for px in range(canvas_w):
            idx = (py * canvas_w + px) * 3
            canvas[idx] = HEADER_BG[0]
            canvas[idx + 1] = HEADER_BG[1]
            canvas[idx + 2] = HEADER_BG[2]
    y += header_h + 10
    
    # Header text
    blit_text(canvas, canvas_w, 40, y, "WORLD NEWS - 4 DECEMBER 2026", HEADER_TEXT, scale)
    y += 40
    
    # Subtitle line
    blit_text(canvas, canvas_w, 40, y, "the day's stories in one image", SUBTITLE_TEXT, scale)
    y += 40
    
    # News items (7 items)
    item_height = 80
    bullet_size = 16
    
    for i, headline in enumerate(HEADLINES):
        accent = ACCENT_COLORS[i % len(ACCENT_COLORS)]
        item_top = y
        
        # Draw small colored square bullet
        bx = 40
        by = y + 8
        for dy in range(bullet_size):
            for dx in range(bullet_size):
                px = bx + dx
                py = by + dy
                idx = (py * canvas_w + px) * 3
                canvas[idx] = accent[0]
                canvas[idx + 1] = accent[1]
                canvas[idx + 2] = accent[2]
        
        # Wrap and draw headline
        wrapped = wrap_text(headline, 60)
        tx = bx + bullet_size + 16
        ty = y + 8
        
        for line in wrapped[:2]:  # max 2 lines
            blit_text(canvas, canvas_w, tx, ty, line, HEADER_TEXT, scale)
            ty += 24  # line height
        
        # Separator line (thin) below item
        sep_y = item_top + item_height - 10
        for px in range(30, canvas_w - 30):
            idx = (sep_y * canvas_w + px) * 3
            canvas[idx] = SEP_COLOR[0]
            canvas[idx + 1] = SEP_COLOR[1]
            canvas[idx + 2] = SEP_COLOR[2]
        
        y += item_height
    
    # Footer
    y += 10
    blit_text(canvas, canvas_w, 40, y, "compiled from public reporting", FOOTER_TEXT, scale)
    
    # Convert to rows for PNG
    pixels = []
    for py in range(canvas_h):
        row = bytes(canvas[py * canvas_w * 3 : (py + 1) * canvas_w * 3])
        pixels.append(row)
    
    # Write PNG
    out_path = os.path.join(output_dir, 'entry.png')
    os.makedirs(output_dir, exist_ok=True)
    write_png(out_path, canvas_w, canvas_h, pixels)
    return out_path

def main():
    """Main entry: render entry.png into the grader's output dir (MAKEFUN_OUTPUT_DIR), else ./output."""
    output_dir = os.environ.get('MAKEFUN_OUTPUT_DIR') or os.path.join(os.getcwd(), 'output')
    out_path = render_entry(output_dir)
    return out_path

if __name__ == '__main__':
    main()
