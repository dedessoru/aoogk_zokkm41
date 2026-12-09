import argparse
import struct
import zlib
from pathlib import Path

WIDTH = 960
HEIGHT = 540


def read_canvas(dataset: Path) -> bytearray:
    pixels = bytearray([255]) * (WIDTH * HEIGHT)
    with dataset.open(encoding="utf-8-sig") as source:
        for line_number, line in enumerate(source, start=1):
            if not line.strip():
                continue
            try:
                x, y = map(int, line.split())
            except ValueError as error:
                raise ValueError(f"{dataset}:{line_number}: expected two integers") from error
            if not (0 <= x < WIDTH and 0 <= y < HEIGHT):
                raise ValueError(f"{dataset}:{line_number}: point ({x}, {y}) outside canvas")
            row = HEIGHT - 1 - y
            pixels[row * WIDTH + x] = 0
    return pixels


def png_chunk(kind: bytes, data: bytes) -> bytes:
    checksum = zlib.crc32(kind + data)
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", checksum)


def write_png(output: Path, pixels: bytearray) -> None:
    header = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 0, 0, 0, 0)
    rows = b"".join(
        b"\x00" + pixels[start:start + WIDTH]
        for start in range(0, len(pixels), WIDTH)
    )
    output.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", header)
        + png_chunk(b"IDAT", zlib.compress(rows))
        + png_chunk(b"IEND", b"")
    )


def main() -> None:
    folder = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="Plot integer coordinate pairs as a PNG.")
    parser.add_argument("dataset", nargs="?", type=Path, default=folder / "DS0.txt")
    parser.add_argument("output", nargs="?", type=Path, default=folder / "result.png")
    args = parser.parse_args()
    try:
        write_png(args.output, read_canvas(args.dataset))
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
