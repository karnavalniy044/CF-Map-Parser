#!/usr/bin/env python3
"""Experimental CFWLD005 top-down geometry exporter for Dust2."""
import gzip, math, struct
from pathlib import Path

SOURCE = Path('Dust2.cfworld.cfz')
OUT = Path('out')
START = 0x310
RECORD = struct.Struct('<12f')
SPAWN_COUNT_OFFSET = 0xFC
SPAWN_OFFSET = 0x100

def read_map():
    raw = SOURCE.read_bytes()
    try: data = gzip.decompress(raw)
    except OSError: data = raw
    if not data.startswith(b'CFWLD005'):
        raise SystemExit(f'Unexpected map magic: {data[:8]!r}')
    return data

def parse_spawns(data):
    count = struct.unpack_from('<I', data, SPAWN_COUNT_OFFSET)[0]
    if count > 256 or SPAWN_OFFSET + count * 12 > len(data):
        raise SystemExit(f'Spawn header invalid: count={count}')
    return [struct.unpack_from('<3f', data, SPAWN_OFFSET + i * 12) for i in range(count)]

def parse_triangles(data):
    triangles, pos, bad = [], START, None
    while pos + RECORD.size <= len(data):
        v = RECORD.unpack_from(data, pos)
        xyz, n = v[:9], v[9:12]
        if not all(math.isfinite(x) and abs(x) < 10000 for x in xyz):
            bad = (pos, 'non-finite/out-of-range vertex'); break
        nl = math.sqrt(sum(x*x for x in n))
        if not math.isfinite(nl) or not 0.80 <= nl <= 1.20:
            bad = (pos, f'normal length {nl:.4g}'); break
        a, b, c = (v[0],v[2]), (v[3],v[5]), (v[6],v[8])
        triangles.append((a,b,c,(v[1]+v[4]+v[7])/3.0,n))
        pos += RECORD.size
    return triangles, pos, bad

def main():
    data = read_map()
    spawns = parse_spawns(data)
    tris, end, bad = parse_triangles(data)
    if len(tris) < 100:
        raise SystemExit(f'Only {len(tris)} plausible records found from {START:#x}; refusing to render.')
    xs = [p[0] for t in tris for p in t[:3]] + [p[0] for p in spawns]
    zs = [p[1] for t in tris for p in t[:3]] + [p[2] for p in spawns]
    minx,maxx,minz,maxz = min(xs),max(xs),min(zs),max(zs)
    raw_bounds = (minx,maxx,minz,maxz)
    pad = max(maxx-minx,maxz-minz)*0.025
    minx-=pad; maxx+=pad; minz-=pad; maxz+=pad
    width=height=1400
    scale=min((width-40)/(maxx-minx or 1),(height-40)/(maxz-minz or 1))
    ox=(width-(maxx-minx)*scale)/2; oy=(height-(maxz-minz)*scale)/2
    def xy(x,z): return ox+(x-minx)*scale, height-(oy+(z-minz)*scale)
    OUT.mkdir(exist_ok=True)
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
         '<rect width="100%" height="100%" fill="#11151b"/>',
         '<g fill="none" stroke="#b8c5d6" stroke-width="1.15" stroke-linejoin="round" opacity="0.62">']
    for a,b,c,y,n in tris:
        p1,p2,p3=xy(*a),xy(*b),xy(*c)
        svg.append(f'<path d="M{p1[0]:.1f},{p1[1]:.1f} L{p2[0]:.1f},{p2[1]:.1f} L{p3[0]:.1f},{p3[1]:.1f} Z"/>')
    svg.append('</g><g fill="#f2f5f8" stroke="#11151b" stroke-width="2">')
    for i,p in enumerate(spawns):
        x,y=xy(p[0],p[2])
        svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5"><title>Spawn {i+1}: X={p[0]:.2f}, Y={p[1]:.2f}, Z={p[2]:.2f}</title></circle>')
    svg.append('</g></svg>')
    (OUT/'dust2_topdown.svg').write_text('\n'.join(svg))
    report=['CFWLD005 Dust2 top-down extraction (experimental)',f'Decompressed bytes: {len(data)}',f'Triangle record start: {START:#x}',f'Record size: {RECORD.size} bytes',f'Candidate triangle records: {len(tris)}',f'Candidate block end: {end:#x}',f'Stop reason: {bad}',f'X bounds: {raw_bounds[0]:.3f} .. {raw_bounds[1]:.3f}',f'Z bounds: {raw_bounds[2]:.3f} .. {raw_bounds[3]:.3f}',f'Spawn count: {len(spawns)}','Spawn coordinates (X,Y,Z):']
    report += [f'{i+1}: {p[0]:.3f}, {p[1]:.3f}, {p[2]:.3f}' for i,p in enumerate(spawns)]
    (OUT/'dust2_2d_report.txt').write_text('\n'.join(report))
    print('\n'.join(report[:12]))

if __name__=='__main__': main()
