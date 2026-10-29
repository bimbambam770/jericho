#!/usr/bin/env python3
"""Apply opaque dress panels to the original reference with ImageMagick."""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / 'ref/characters/paninat-daniel'
SOURCE = FOLDER / 'grok_1791085493097.jpg'
OUTPUT = FOLDER / 'grok_1791085493097-covered.png'

paths = [
    'M 269,143 L 286,147 Q 305,171 323,147 L 341,143 L 354,176 Q 371,205 368,230 L 360,260 Q 365,290 379,324 L 387,409 L 408,660 Q 326,693 214,668 L 239,398 L 247,319 L 259,262 L 249,228 Q 245,199 259,177 Z',
    'M 489,143 L 506,147 Q 525,171 543,147 L 561,143 L 574,176 Q 591,205 588,230 L 580,260 Q 585,290 599,324 L 607,409 L 628,660 Q 546,693 434,668 L 459,398 L 467,319 L 479,262 L 469,228 Q 465,199 479,177 Z',
    'M 736,154 L 750,154 Q 754,165 750,176 Q 739,200 744,227 L 753,251 L 751,264 L 755,311 L 767,360 L 779,383 L 795,353 Q 812,369 818,406 L 843,669 Q 753,691 675,659 L 701,407 L 712,329 Q 726,286 731,262 Q 705,248 698,227 Q 691,205 707,185 Z',
    'M 903,147 L 922,153 Q 951,176 984,152 L 1004,146 L 1012,172 L 1009,226 L 1004,262 Q 1014,296 1026,321 L 1031,392 L 1049,666 Q 962,689 883,670 L 899,398 L 907,318 Q 918,286 915,260 L 900,222 L 897,172 Z',
    'M 57,533 Q 78,550 99,553 Q 115,550 133,535 L 153,551 L 170,592 L 190,650 L 197,708 L 7,708 L 8,636 L 24,575 Z',
    'M 1069,314 Q 1103,316 1121,330 Q 1140,349 1165,331 L 1200,304 L 1243,278 L 1269,278 L 1270,463 L 1068,463 Z',
]
parts = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720" viewBox="0 0 1280 720">',
    '<defs><linearGradient id="linen" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#891f24"/><stop offset="0.32" stop-color="#c4383d"/><stop offset="0.6" stop-color="#d04548"/><stop offset="1" stop-color="#8d2026"/></linearGradient></defs>',
]
for path in paths:
    parts.append(f'<path d="{path}" fill="#bd303b"/>')
for offset in (0, 220):
    parts.append(f'<path d="M {259+offset},262 Q {309+offset},270 {360+offset},260" fill="none" stroke="#603c2c" stroke-width="7"/>')
    parts.append(f'<path d="M {280+offset},290 Q {270+offset},440 {254+offset},650 M {326+offset},293 Q {341+offset},469 {349+offset},668 M {353+offset},322 Q {366+offset},508 {385+offset},655" fill="none" stroke="#a92b32" stroke-width="3" opacity="0.55"/>')
parts.append('<path d="M 732,261 Q 757,270 788,262 M 915,260 Q 957,270 1004,262" fill="none" stroke="#603c2c" stroke-width="7"/>')
parts.append('</svg>')
with tempfile.TemporaryDirectory(prefix='paninat-clothing-') as temporary:
    overlay = Path(temporary) / 'coverage.svg'
    overlay.write_text(''.join(parts), encoding='utf-8')
    subprocess.run(['convert', str(SOURCE), '-background', 'none', str(overlay), '-compose', 'Over', '-composite', str(OUTPUT)], check=True)
print(OUTPUT)
