import argparse
from pathlib import Path

from PIL import Image, ImageDraw

WIDTH, HEIGHT = 960, 540
NEIGHBORS = tuple(
    (dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy
)
FRAME = [(0, 0), (WIDTH - 1, 0), (WIDTH - 1, HEIGHT - 1), (0, HEIGHT - 1)]
Pixel = tuple[int, int]
Point = tuple[float, float]


def read_points(path: Path) -> set[Pixel]:
    points = set()
    with path.open(encoding="utf-8-sig") as source:
        for number, line in enumerate(source, 1):
            if not line.strip():
                continue
            try:
                x, y = map(int, line.split())
            except ValueError as error:
                raise ValueError(f"{path}:{number}: expected two integers") from error
            if not (0 <= x < WIDTH and 0 <= y < HEIGHT):
                raise ValueError(f"{path}:{number}: point outside the canvas")
            points.add((x, y))
    return points


def component_centroids(points: set[Pixel]) -> list[Point]:
    remaining = points.copy()
    centers = []
    while remaining:
        stack = [remaining.pop()]
        x_sum = y_sum = count = 0
        while stack:
            x, y = stack.pop()
            x_sum += x
            y_sum += y
            count += 1
            for dx, dy in NEIGHBORS:
                neighbor = (x + dx, y + dy)
                if neighbor in remaining:
                    remaining.remove(neighbor)
                    stack.append(neighbor)
        centers.append((x_sum / count, y_sum / count))
    return sorted(centers)


def clip_cell(polygon: list[Point], site: Point, other: Point) -> list[Point]:
    # The midpoint lies on the bisector and the normal points toward other.
    nx, ny = other[0] - site[0], other[1] - site[1]
    mx, my = (site[0] + other[0]) / 2, (site[1] + other[1]) / 2
    clipped = []
    previous = polygon[-1]
    previous_value = nx * (previous[0] - mx) + ny * (previous[1] - my)
    for current in polygon:
        value = nx * (current[0] - mx) + ny * (current[1] - my)
        if (previous_value <= 0) != (value <= 0):
            t = previous_value / (previous_value - value)
            clipped.append((
                previous[0] + t * (current[0] - previous[0]),
                previous[1] + t * (current[1] - previous[1]),
            ))
        if value <= 0:
            clipped.append(current)
        previous, previous_value = current, value
    return clipped


def voronoi_cells(centers: list[Point]) -> list[list[Point]]:
    sites = list(dict.fromkeys(centers))
    cells = []
    for site in sites:
        polygon = FRAME.copy()
        for other in sites:
            if other != site:
                polygon = clip_cell(polygon, site, other)
                if not polygon:
                    break
        cells.append(polygon)
    return cells


def pixel(point: Point) -> Pixel:
    x, y = point
    return round(x), HEIGHT - 1 - round(y)


def draw_centers(image: Image.Image, centers: list[Point]) -> None:
    drawing = ImageDraw.Draw(image)
    for center in centers:
        x, y = pixel(center)
        drawing.ellipse((x - 2, y - 2, x + 2, y + 2), fill="#c62035")


def save_images(points: set[Pixel], centers: list[Point], folder: Path) -> None:
    base = Image.new("RGB", (WIDTH, HEIGHT), "white")
    if points:
        ImageDraw.Draw(base).point([pixel(point) for point in points], fill=(230, 230, 230))

    centroid_image = base.copy()
    draw_centers(centroid_image, centers)
    centroid_image.save(folder / "centroids.png")

    drawing = ImageDraw.Draw(base)
    for cell in voronoi_cells(centers):
        if len(cell) >= 3:
            outline = [pixel(vertex) for vertex in cell]
            drawing.line(outline + outline[:1], fill="#245ba8")
    draw_centers(base, centers)
    base.save(folder / "voronoi.png")


def main() -> None:
    folder = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="Plot component centroids and their Voronoi diagram.")
    parser.add_argument("dataset", nargs="?", type=Path, default=folder.parent / "lab2" / "DS0.txt")
    args = parser.parse_args()
    try:
        points = read_points(args.dataset)
        centers = component_centroids(points)
        save_images(points, centers, folder)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(f"{len(points)} points, {len(centers)} connected components")


if __name__ == "__main__":
    main()
