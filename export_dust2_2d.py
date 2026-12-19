#!/usr/bin/env python3
import gzip
import struct
import math
from pathlib import Path

SOURCE = Path("Dust2.cfworld.cfz")
OUT = Path("out")

def main():
    raw = SOURCE.read_bytes()

    try:
        data = gzip.decompress(raw)
    except OSError:
        data = raw

    if data[:8] != b"CFWLD005":
        raise SystemExit(f"Wrong magic: {data[:8]!r}")

    OUT.mkdir(exist_ok=True)
    report = []

    def log(value=""):
        report.append(str(value))

    log("DUST2 RAW STRUCTURE DIAGNOSTIC")
    log(f"Compressed size: {len(raw)}")
    log(f"Decompressed size: {len(data)}")
    log(f"Magic: {data[:8]!r}")
    log()

    # Header bytes
    log("HEADER: 0x00 - 0x310")
    for off in range(0, min(0x310, len(data)), 16):
        chunk = data[off:off+16]
        log(f"{off:08X}: {chunk.hex(' ')}")

    # Spawn array
    log()
    log("SPAWN DATA")
    count = struct.unpack_from("<I", data, 0xFC)[0]
    log(f"Count at 0xFC: {count}")

    if count <= 256 and 0x100 + count * 12 <= len(data):
        for i in range(count):
            p = struct.unpack_from("<3f", data, 0x100 + i * 12)
            log(f"{i:03}: X={p[0]:.4f}, Y={p[1]:.4f}, Z={p[2]:.4f}")
    else:
        log("Spawn count rejected as invalid")

    # Raw 48-byte records: no assumptions about their meaning
    log()
    log("RAW 48-BYTE RECORDS")
    log("Each record is shown as HEX and 12 little-endian floats.")

    for off in range(0x300, min(0x900, len(data) - 47), 48):
        chunk = data[off:off+48]
        values = struct.unpack("<12f", chunk)

        log()
        log(f"OFFSET {off:#x}")
        log("HEX: " + chunk.hex(" "))
        log("FLOATS: " + ", ".join(
            f"{v:.5g}" if math.isfinite(v) else str(v)
            for v in values
        ))

    # Find interesting format markers
    log()
    log("FORMAT MARKERS")
    for marker in (b"CFPTS001", b"CFWLD003", b"CFWLD004", b"CFWLD005"):
        positions = []
        start = 0
        while True:
            pos = data.find(marker, start)
            if pos < 0:
                break
            positions.append(hex(pos))
            start = pos + 1
        log(f"{marker!r}: {positions[:30]}")

    output = OUT / "geometry_diagnostic.txt"
    output.write_text("\n".join(report), encoding="utf-8")

    print(f"Diagnostic created: {output}")
    print(f"Report lines: {len(report)}")
    print(f"Decompressed bytes: {len(data)}")

if __name__ == "__main__":
    main()
