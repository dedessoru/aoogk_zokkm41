import argparse
from pathlib import Path

from PIL import Image, ImageDraw

WIDTH, HEIGHT = 960, 540
BLUE = (0, 0, 255)
Point = tuple[int, int]


def read_points(path: Path) -> list[Point]:
    points = []
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        try:
            x, y = map(int, line.split())
        except ValueError as error:
            raise ValueError(f"{path}:{number}: expected two integers") from error
        if not (0 <= x < WIDTH and 0 <= y < HEIGHT):
            raise ValueError(f"{path}:{number}: point outside the canvas")
        points.append((x, y))
    return points


def cross(a: Point, b: Point, c: Point) -> int:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def convex_hull(points: list[Point]) -> list[Point]:
    ordered = sorted(set(points))
    if len(ordered) <= 1:
        return ordered

    chains = []
    for sequence in (ordered, reversed(ordered)):
        chain = []
        for point in sequence:
            while len(chain) >= 2 and cross(chain[-2], chain[-1], point) <= 0:
                chain.pop()
            chain.append(point)
        chains.append(chain[:-1])
    return chains[0] + chains[1]


def pixel(point: Point) -> Point:
    x, y = point
    return x, HEIGHT - 1 - y


def save_images(points: list[Point], hull: list[Point], folder: Path) -> None:
    vertices = [pixel(point) for point in hull]
    for name, show_points in (("hull.png", False), ("points_and_hull.png", True)):
        image = Image.new("RGB", (WIDTH, HEIGHT), "white")
        draw = ImageDraw.Draw(image)
        if show_points and points:
            draw.point([pixel(point) for point in points], fill="black")
        if len(vertices) == 1:
            draw.point(vertices[0], fill=BLUE)
        elif vertices:
            draw.line(vertices + vertices[:1], fill=BLUE)
        image.save(folder / name)


def main() -> None:
    folder = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="Build and draw a convex hull.")
    parser.add_argument("dataset", nargs="?", type=Path, default=folder.parent / "lab2" / "DS0.txt")
    args = parser.parse_args()
    try:
        points = read_points(args.dataset)
        hull = convex_hull(points)
        (folder / "hull.txt").write_text(
            "".join(f"{x} {y}\n" for x, y in hull), encoding="utf-8"
        )
        save_images(points, hull, folder)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
