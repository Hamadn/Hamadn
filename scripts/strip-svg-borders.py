#!/usr/bin/env python3
"""Strip card border strokes + stray white backgrounds from generated profile SVGs."""
import glob
import re

for f in glob.glob("profile/*.svg"):
    s = open(f, encoding="utf-8").read()
    # remove border stroke on the card background rect
    s = re.sub(r'(data-testid="card-bg"[^>]*?)stroke="[^"]*"', r'\1stroke="none"', s)
    s = s.replace('stroke-opacity="1"', 'stroke-opacity="0"')
    # strip hairline card border width on rects/paths
    s = s.replace("stroke-width='1'", "stroke-width='0'")
    s = s.replace('stroke-width="1"', 'stroke-width="0"')
    # transparent backgrounds (kill stray white rect)
    s = s.replace("fill='white'", "fill='none'")
    s = s.replace('fill="white"', 'fill="none"')
    open(f, "w", encoding="utf-8").write(s)

print("stripped borders + transparent bg from profile/*.svg")
