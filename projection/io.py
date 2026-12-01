"""File input/output: NRRD volumes, CSV plane lists, MP4 videos.

SRS: FR-1 (load NRRD), FR-6 (invalid plane -> error frame), FR-9 (read CSV),
FR-10 (write MP4), FR-11 (same brightness scale for every frame).
"""
from __future__ import annotations

import re
import textwrap
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .plane import Plane, PlaneError


# --------------------------------------------------------------------- NRRD
def load_volume(path: str | Path) -> np.ndarray:
    """Load a 3D NRRD file as M[x][y][z] (axis order = the file's 'sizes' order)."""
    import nrrd  # pynrrd

    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"{path}: file not found")
    try:
        data, _header = nrrd.read(str(path), index_order="F")
    except Exception as e:  # pynrrd raises several error types for bad files
        raise ValueError(f"{path}: not a valid NRRD file ({e})") from None
    if data.ndim != 3:
        raise ValueError(f"{path}: expected a 3D volume, got {data.ndim} dimensions")
    return data


# --------------------------------------------------------------------- CSV
_SEPARATORS = re.compile(r"[,;\s]+")   # comma, semicolon or whitespace


def _to_number(cell: str) -> float | None:
    try:
        return float(cell)
    except ValueError:
        return None


def _drop_point_count(numbers: list[float]) -> list[float]:
    """10 or 13 numbers = a leading point count (3 or 4) + the coordinates."""
    if len(numbers) not in (10, 13):
        return numbers                        # 9 or 12: no count; anything else: Plane reports it
    count, coords = numbers[0], numbers[1:]
    if count not in (3, 4):
        raise PlaneError(f"got {len(numbers)} numbers, so the first should be the number "
                         f"of points (3 or 4), but it is {count:g}")
    if len(coords) != 3 * count:
        raise PlaneError(f"the line says {count:g} points but has {len(coords)} coordinates "
                         f"(expected {3 * int(count)})")
    return coords


@dataclass(frozen=True)
class PlaneEntry:
    """One plane line of the CSV: a valid plane, or the reason it is not valid.

    Exactly one of `plane` and `error` is set. `error` is the rule that is
    broken (without the file name; `line` says where to look).
    """
    line: int
    plane: Plane | None = None
    error: str | None = None


def read_plane_entries(path: str | Path) -> list[PlaneEntry]:
    """Read the CSV and return one entry per plane line, in file order.

    A line that does not describe a valid plane (not isosceles, a word instead
    of a number, wrong count of numbers, ...) does not stop the reading: it
    becomes an entry with `error` set, so the caller can decide what to do
    (the demo shows an error frame, FR-6). The file itself must be readable
    and hold at least one plane line, otherwise ValueError / FileNotFoundError.

    Format: one plane per line, 9 or 12 numbers. A line may also start with
    the number of points (3 or 4), as in "3,ax,ay,az,bx,by,bz,cx,cy,cz"
    (10 numbers) or "4,..." (13 numbers); the count must match the
    coordinates that follow. Empty cells at the end of a line (",,,") are
    ignored. Numbers may be separated by commas, semicolons or spaces. Blank
    lines and lines starting with '#' are skipped. The first non-comment line
    is skipped as a header only if it contains no numbers at all (for example
    "ax,ay,az,..."). A line that mixes numbers and text is never a header: it
    is an error entry, so a typo in the first plane is never dropped silently.
    """
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"{path}: file not found")
    entries: list[PlaneEntry] = []
    header_allowed = True
    with open(path, encoding="utf-8-sig") as f:   # utf-8-sig: ignore a BOM from Excel
        for line_no, line in enumerate(f, start=1):
            text = line.strip()
            if not text or text.startswith("#"):
                continue
            cells = [c for c in _SEPARATORS.split(text) if c]
            numbers = [_to_number(c) for c in cells]
            if None in numbers:
                if header_allowed and all(n is None for n in numbers):
                    header_allowed = False
                    continue  # header line
                bad = [c for c, n in zip(cells, numbers) if n is None]
                entries.append(PlaneEntry(line_no, error=f"not a number: {', '.join(bad)}"))
                header_allowed = False
                continue
            header_allowed = False
            try:
                entries.append(PlaneEntry(line_no, plane=Plane.from_points(_drop_point_count(numbers))))
            except PlaneError as e:
                entries.append(PlaneEntry(line_no, error=str(e)))
    if not entries:
        raise ValueError(f"{path}: no planes found")
    return entries


def read_planes(path: str | Path) -> list[Plane]:
    """Strict version of read_plane_entries: the first invalid line raises ValueError.

    The message names the file and the line number.
    """
    planes: list[Plane] = []
    for entry in read_plane_entries(path):
        if entry.error is not None:
            raise ValueError(f"{path}, line {entry.line}: {entry.error}")
        planes.append(entry.plane)
    return planes


def check_output_path(path: str | Path) -> Path:
    """Fail early (before any work) if the output file cannot be created."""
    path = Path(path)
    folder = path.parent if str(path.parent) else Path(".")
    if not folder.is_dir():
        raise FileNotFoundError(f"{path}: output folder {folder} does not exist")
    if path.is_dir():
        raise IsADirectoryError(f"{path}: is a folder, not a file name")
    if path.suffix.lower() != ".mp4":
        raise ValueError(f"{path}: the output file must end with .mp4")
    return path


# --------------------------------------------------------------------- video
def intensity_window(volume: np.ndarray, low_pct: float = 0.5, high_pct: float = 99.5) -> tuple[float, float]:
    """One brightness range for the whole video (FR-11), taken from the volume.

    Percentiles instead of min/max, so a few extreme voxels don't make the
    whole image dark. Every 4th voxel per axis is enough to estimate them.
    """
    sample = volume[::4, ::4, ::4]
    lo, hi = np.percentile(sample, [low_pct, high_pct])
    return float(lo), float(hi)


def to_uint8(image: np.ndarray, lo: float, hi: float) -> np.ndarray:
    """Map values in [lo, hi] to grey levels 0..255 (values outside are clipped)."""
    if hi <= lo:
        hi = lo + 1
    scaled = (image.astype(np.float32) - lo) * (255.0 / (hi - lo))
    return np.clip(scaled, 0, 255).astype(np.uint8)


ERROR_FRAME_MIN_SHAPE = (160, 320)   # (height, width): big enough to read the message


def error_frame(line: int, message: str, shape: tuple[int, int] = ERROR_FRAME_MIN_SHAPE) -> np.ndarray:
    """A black grey-level frame that marks a plane that could not be projected (FR-6).

    It shows a white border, a cross, and the CSV line number with the broken
    rule. `shape` is (height, width); it is made at least ERROR_FRAME_MIN_SHAPE.
    """
    from PIL import Image, ImageDraw, ImageFont

    h = max(int(shape[0]), ERROR_FRAME_MIN_SHAPE[0])
    w = max(int(shape[1]), ERROR_FRAME_MIN_SHAPE[1])
    img = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, w - 1, h - 1], outline=255, width=3)
    draw.line([0, 0, w - 1, h - 1], fill=90, width=2)
    draw.line([0, h - 1, w - 1, 0], fill=90, width=2)
    try:
        font = ImageFont.load_default(size=14)       # Pillow >= 10.1
    except TypeError:
        font = ImageFont.load_default()
    lines = [f"ERROR: invalid plane (CSV line {line})"]
    lines += textwrap.wrap(message, width=max(20, (w - 24) // 8)) or [""]
    y = 12
    for text in lines:
        box = draw.textbbox((12, y), text, font=font)
        draw.rectangle([box[0] - 3, box[1] - 2, box[2] + 3, box[3] + 2], fill=0)   # readable over the cross
        draw.text((12, y), text, fill=255, font=font)
        y += (box[3] - box[1]) + 8
    return np.asarray(img, dtype=np.uint8).copy()


def write_video(frames: list[np.ndarray], path: str | Path, fps: int = 10) -> None:
    """Write grey uint8 frames (possibly of different sizes) to an MP4 file.

    Every frame is centred on a black canvas as large as the largest frame,
    rounded up to a multiple of 16 (the H.264 video format needs that).
    """
    import imageio.v2 as imageio

    if not frames:
        raise ValueError("no frames to write")
    block = 16
    H = -(-max(f.shape[0] for f in frames) // block) * block
    W = -(-max(f.shape[1] for f in frames) // block) * block
    with imageio.get_writer(str(path), fps=fps, codec="libx264", quality=8,
                            macro_block_size=block, pixelformat="yuv420p") as writer:
        for f in frames:
            canvas = np.zeros((H, W), dtype=np.uint8)
            y0, x0 = (H - f.shape[0]) // 2, (W - f.shape[1]) // 2
            canvas[y0:y0 + f.shape[0], x0:x0 + f.shape[1]] = f
            writer.append_data(np.stack([canvas] * 3, axis=-1))  # grey -> RGB
