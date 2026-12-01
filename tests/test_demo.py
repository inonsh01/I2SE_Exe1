"""End-to-end tests of the demo Ex0.py: TC-D1 ... TC-D7, TC-D9 ... TC-D14 in docs/TESTING.md."""
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
CUBE = ROOT / "data" / "synthetic_cube.nrrd"           # 64^3, bright cube 16..47 (value 200)

# three planes through the cube: horizontal rectangle, vertical rectangle, triangle
THREE_PLANES = (
    "# test planes\n"
    "0,32,0, 0,32,63, 63,32,0, 63,32,63\n"
    "32,0,0, 32,0,63, 32,63,0, 32,63,63\n"
    "0,32,31.5, 63,32,0, 63,32,63\n"
)


def run_demo(*args):
    """Run Ex0.py exactly like a user does, from the command line."""
    return subprocess.run([sys.executable, str(ROOT / "Ex0.py"), *map(str, args)],
                          capture_output=True, text=True, cwd=ROOT)


@pytest.fixture
def planes_csv(tmp_path):
    f = tmp_path / "planes.csv"
    f.write_text(THREE_PLANES)
    return f


def test_tc_d1_video_has_one_frame_per_plane(tmp_path, planes_csv):
    import imageio.v2 as imageio
    out = tmp_path / "out.mp4"
    r = run_demo(CUBE, planes_csv, out)
    assert r.returncode == 0, r.stderr
    assert out.is_file()
    assert imageio.get_reader(str(out)).count_frames() == 3


def test_tc_d2_frames_in_csv_order(tmp_path, planes_csv):
    import imageio.v2 as imageio
    from projection import Plane, Projector
    from projection.io import intensity_window, load_volume, to_uint8

    r = run_demo(CUBE, planes_csv, tmp_path / "out.mp4", "--png-dir", tmp_path / "png")
    assert r.returncode == 0, r.stderr
    volume = load_volume(CUBE)
    lo, hi = intensity_window(volume)
    lines = [l for l in THREE_PLANES.splitlines() if l and not l.startswith("#")]
    for i, line in enumerate(lines):
        expected = to_uint8(Projector(volume).project(Plane.from_points([float(v) for v in line.split(",")])), lo, hi)
        frame = imageio.imread(tmp_path / "png" / f"frame_{i:04d}.png")
        np.testing.assert_array_equal(frame, expected)


def test_tc_d3_cube_visible(tmp_path, planes_csv):
    import imageio.v2 as imageio
    r = run_demo(CUBE, planes_csv, tmp_path / "out.mp4", "--png-dir", tmp_path / "png")
    assert r.returncode == 0, r.stderr
    frame = imageio.imread(tmp_path / "png" / "frame_0000.png")
    assert frame.max() == 255 and frame.min() == 0           # bright cube on black
    assert (frame == 255).sum() == 32 * 32


def test_tc_d4_triangles_and_rectangles_mixed(tmp_path, planes_csv):
    r = run_demo(CUBE, planes_csv, tmp_path / "out.mp4")     # lines 1-2: 12 numbers, line 3: 9
    assert r.returncode == 0, r.stderr
    assert "planes: 3" in r.stdout


def test_tc_d5_missing_nrrd(tmp_path, planes_csv):
    out = tmp_path / "out.mp4"
    r = run_demo(tmp_path / "missing.nrrd", planes_csv, out)
    assert r.returncode != 0
    assert "not found" in r.stderr
    assert not out.exists()


def test_tc_d6_invalid_plane_gives_an_error_frame(tmp_path):
    """FR-6: an invalid plane does not stop the run; its frame is an error frame."""
    import imageio.v2 as imageio
    from projection import Plane, Projector
    from projection.io import intensity_window, load_volume, to_uint8

    bad = tmp_path / "bad.csv"
    bad.write_text("0,32,31.5, 63,32,0, 63,32,63\n"          # line 1: valid
                   "0,0,0, 0,10,0, 3,3,0\n"                  # line 2: legs differ
                   "32,0,0, 32,0,63, 32,63,0, 32,63,63\n")   # line 3: valid
    out = tmp_path / "out.mp4"
    r = run_demo(CUBE, bad, out, "--png-dir", tmp_path / "png")
    assert r.returncode == 0, r.stderr
    assert "line 2" in r.stderr and "legs differ" in r.stderr    # a warning names the line and the rule
    assert "Traceback" not in r.stderr
    assert imageio.get_reader(str(out)).count_frames() == 3      # one frame per CSV line

    volume = load_volume(CUBE)
    lo, hi = intensity_window(volume)
    projector = Projector(volume)
    frames = [imageio.imread(tmp_path / "png" / f"frame_{i:04d}.png") for i in range(3)]
    # the valid planes give their normal frames, in CSV order
    np.testing.assert_array_equal(
        frames[0], to_uint8(projector.project(Plane.from_points([0, 32, 31.5, 63, 32, 0, 63, 32, 63])), lo, hi))
    np.testing.assert_array_equal(
        frames[2], to_uint8(projector.project(Plane.from_points([32, 0, 0, 32, 0, 63, 32, 63, 0, 32, 63, 63])), lo, hi))
    # the invalid plane is a marked, mostly black frame
    # (the exact text of the error frame is checked in test_io, TC-IO14)
    assert frames[1].max() == 255 and (frames[1] == 0).mean() > 0.5
    assert frames[1].shape[0] >= 160 and frames[1].shape[1] >= 320


def test_tc_d12_every_kind_of_bad_line_gives_an_error_frame(tmp_path):
    import imageio.v2 as imageio
    bad = tmp_path / "bad.csv"
    bad.write_text("0,32,0, 0,32,63, 63,32,0, 63,32,63\n"     # valid
                   "0,0,0, 1,0,0, 2,0,0\n"                    # collinear
                   "0,0,0, 0,10,0, 3,3,x\n"                   # not a number
                   "1,2,3, 4,5\n"                             # wrong count
                   "0,0,0, 1e5,0,0, 0,1e5,0\n"                # too large
                   "0,32,0, 0,32,63, 63,32,0, 63,32,63\n")    # valid
    out = tmp_path / "out.mp4"
    r = run_demo(CUBE, bad, out)
    assert r.returncode == 0, r.stderr
    assert r.stderr.count("warning:") == 4
    assert "Traceback" not in r.stderr
    assert imageio.get_reader(str(out)).count_frames() == 6


def test_tc_d13_all_planes_invalid_still_gives_a_video(tmp_path):
    import imageio.v2 as imageio
    bad = tmp_path / "bad.csv"
    bad.write_text("0,0,0, 0,10,0, 3,3,0\n0,0,0, 1,0,0, 2,0,0\n")
    out = tmp_path / "out.mp4"
    r = run_demo(CUBE, bad, out)
    assert r.returncode == 0, r.stderr
    assert imageio.get_reader(str(out)).count_frames() == 2


def test_tc_d14_csv_without_planes_is_still_an_error(tmp_path):
    empty = tmp_path / "empty.csv"
    empty.write_text("# no planes\n")
    out = tmp_path / "out.mp4"
    r = run_demo(CUBE, empty, out)
    assert r.returncode != 0
    assert "no planes" in r.stderr
    assert not out.exists()


def test_tc_d7_wrong_arguments(tmp_path):
    r = run_demo(CUBE)
    assert r.returncode != 0
    assert "usage" in r.stderr.lower()


# ----------------------------------------------------------------- TC-D9..D11
def test_tc_d9_output_folder_missing(tmp_path, planes_csv):
    r = run_demo(CUBE, planes_csv, tmp_path / "no_such_folder" / "out.mp4")
    assert r.returncode != 0
    assert "does not exist" in r.stderr
    assert "Traceback" not in r.stderr


def test_tc_d10_plane_too_large(tmp_path):
    import imageio.v2 as imageio
    big = tmp_path / "big.csv"
    big.write_text("0,0,0, 1e5,0,0, 0,1e5,0\n")
    out = tmp_path / "out.mp4"
    r = run_demo(CUBE, big, out)
    assert r.returncode == 0, r.stderr                        # error frame instead of running out of memory
    assert "line 1" in r.stderr and "too large" in r.stderr
    assert "Traceback" not in r.stderr
    assert imageio.get_reader(str(out)).count_frames() == 1


@pytest.mark.parametrize("fps", ["0", "-5", "abc"])
def test_tc_d11_bad_fps(tmp_path, planes_csv, fps):
    r = run_demo(CUBE, planes_csv, tmp_path / "out.mp4", "--fps", fps)
    assert r.returncode != 0
    assert "--fps" in r.stderr
