# Demo Runs: Good, Edge and Bad Cases

Full output of `bash run_demo_cases.sh` (see [EXPERIMENT.md, section 4](EXPERIMENT.md#4-demo-runs-good-edge-and-bad-tc-d-fr-6-nfr-3) for the summary).
Run it yourself from the project folder, with the virtual environment active:

```
bash run_demo_cases.sh
```

```text
######## GOOD RUNS ########

==================================================================
  G1  rotating plane (90 rectangles)
==================================================================
$ python Ex0.py data/MRHead.nrrd examples/rotating.csv results/cases/G1_rotating.mp4
volume: (256, 256, 130) int16, planes: 90
projected 90 planes in 0.028 s (3243 per second)
wrote results/cases/G1_rotating.mp4
-> exit code 0

==================================================================
  G2  axial sweep, top of head to neck
==================================================================
$ python Ex0.py data/MRHead.nrrd examples/axial_sweep.csv results/cases/G2_axial_sweep.mp4
volume: (256, 256, 130) int16, planes: 120
projected 120 planes in 0.037 s (3220 per second)
wrote results/cases/G2_axial_sweep.mp4
-> exit code 0

==================================================================
  G3  triangles (3-point planes)
==================================================================
$ python Ex0.py data/MRHead.nrrd examples/triangles.csv results/cases/G3_triangles.mp4
volume: (256, 256, 130) int16, planes: 40
projected 40 planes in 0.012 s (3211 per second)
wrote results/cases/G3_triangles.mp4
-> exit code 0

==================================================================
  G4  also save every frame as PNG
==================================================================
$ python Ex0.py data/MRHead.nrrd examples/edge/mixed_shapes.csv results/cases/G4_mixed.mp4 --png-dir results/cases/G4_png
volume: (256, 256, 130) int16, planes: 2
projected 2 planes in 0.001 s (2001 per second)
wrote results/cases/G4_mixed.mp4
wrote 2 PNG files to results/cases/G4_png
-> exit code 0

==================================================================
  G5  help
==================================================================
$ python Ex0.py --help
usage: Ex0.py [-h] [--fps FPS] [--png-dir PNG_DIR] nrrd csv mp4

Demo: cut a 3D volume along a list of planes and save the cuts as a video.

Usage:
    python Ex0.py <file.nrrd> <file.csv> <file.mp4> [--fps 10] [--png-dir DIR]

    file.nrrd  the 3D volume
    file.csv   one plane per line: 9 numbers (a, b, c) or 12 (a1, a2, b, c),
               optionally led by the number of points: 3,... or 4,...
    file.mp4   the output video, one frame per plane, in CSV order

A plane that is not valid (not isosceles, a word instead of a number, ...)
does not stop the run: its frame is a black "error frame" that names the CSV
line and the broken rule, and a warning is printed. All other planes give
their normal frames.

positional arguments:
  nrrd               3D volume (NRRD)
  csv                list of planes (CSV)
  mp4                output video (MP4)

options:
  -h, --help         show this help message and exit
  --fps FPS          frames per second in the video (default 10)
  --png-dir PNG_DIR  also save every frame as a PNG in this folder
-> exit code 0

######## EDGE CASES (valid input, unusual result) ########

==================================================================
  E1  triangle and rectangle in one CSV
==================================================================
$ python Ex0.py data/MRHead.nrrd examples/edge/mixed_shapes.csv results/cases/E1_mixed.mp4
volume: (256, 256, 130) int16, planes: 2
projected 2 planes in 0.001 s (1948 per second)
wrote results/cases/E1_mixed.mp4
-> exit code 0

==================================================================
  E2  plane half outside the scan
==================================================================
$ python Ex0.py data/MRHead.nrrd examples/edge/partly_outside.csv results/cases/E2_partly_outside.mp4
volume: (256, 256, 130) int16, planes: 1
projected 1 planes in 0.001 s (1698 per second)
wrote results/cases/E2_partly_outside.mp4
-> exit code 0

==================================================================
  E3  plane completely outside the scan
==================================================================
$ python Ex0.py data/MRHead.nrrd examples/edge/fully_outside.csv results/cases/E3_fully_outside.mp4
volume: (256, 256, 130) int16, planes: 1
projected 1 planes in 0.001 s (1746 per second)
wrote results/cases/E3_fully_outside.mp4
-> exit code 0

######## BAD INPUT ########
# B1-B6, B12-B14: one bad plane -> warning + error frame in the video, exit code 0
# B7-B11, B15-B16: unusable file / argument -> clear message, exit code 2, no video

==================================================================
  B1  plane is not isosceles
==================================================================
$ python Ex0.py data/MRHead.nrrd examples/bad/not_isosceles.csv results/cases/B1.mp4
volume: (256, 256, 130) int16, planes: 2
warning: examples/bad/not_isosceles.csv, line 3: legs differ in length: 263.0309 vs 264.5170 (EPS = 0.001) -> error frame
projected 1 planes in 0.001 s (1463 per second)
wrote results/cases/B1.mp4
-> exit code 0

==================================================================
  B2  three points on one line
==================================================================
$ python Ex0.py data/MRHead.nrrd examples/bad/collinear.csv results/cases/B2.mp4
volume: (256, 256, 130) int16, planes: 1
warning: examples/bad/collinear.csv, line 2: a, b, c are collinear (on one line), so they do not define a plane -> error frame
projected 0 planes in 0.000 s (0 per second)
wrote results/cases/B2.mp4
-> exit code 0

==================================================================
  B3  four points not on one plane
==================================================================
$ python Ex0.py data/MRHead.nrrd examples/bad/not_coplanar.csv results/cases/B3.mp4
volume: (256, 256, 130) int16, planes: 1
warning: examples/bad/not_coplanar.csv, line 2: the four points are not on the same plane -> error frame
projected 0 planes in 0.000 s (0 per second)
wrote results/cases/B3.mp4
-> exit code 0

==================================================================
  B4  trapezoid top wider than base
==================================================================
$ python Ex0.py data/MRHead.nrrd examples/bad/top_wider.csv results/cases/B4.mp4
volume: (256, 256, 130) int16, planes: 1
warning: examples/bad/top_wider.csv, line 2: dist(a1, a2) must be <= dist(b, c) -> error frame
projected 0 planes in 0.000 s (0 per second)
wrote results/cases/B4.mp4
-> exit code 0

==================================================================
  B5  wrong count of numbers
==================================================================
$ python Ex0.py data/MRHead.nrrd examples/bad/wrong_count.csv results/cases/B5.mp4
volume: (256, 256, 130) int16, planes: 1
warning: examples/bad/wrong_count.csv, line 2: expected 9 or 12 numbers, got 7 -> error frame
projected 0 planes in 0.000 s (0 per second)
wrote results/cases/B5.mp4
-> exit code 0

==================================================================
  B6  a word instead of a number
==================================================================
$ python Ex0.py data/MRHead.nrrd examples/bad/not_a_number.csv results/cases/B6.mp4
volume: (256, 256, 130) int16, planes: 2
warning: examples/bad/not_a_number.csv, line 3: not a number: abc -> error frame
projected 1 planes in 0.001 s (1533 per second)
wrote results/cases/B6.mp4
-> exit code 0

==================================================================
  B7  CSV without planes
==================================================================
$ python Ex0.py data/MRHead.nrrd examples/bad/empty.csv results/cases/B7.mp4
error: examples/bad/empty.csv: no planes found
-> exit code 2

==================================================================
  B8  NRRD file does not exist
==================================================================
$ python Ex0.py data/missing.nrrd examples/rotating.csv results/cases/B8.mp4
error: data/missing.nrrd: file not found
-> exit code 2

==================================================================
  B9  CSV file does not exist
==================================================================
$ python Ex0.py data/MRHead.nrrd examples/missing.csv results/cases/B9.mp4
error: examples/missing.csv: file not found
-> exit code 2

==================================================================
  B10 a file that is not NRRD
==================================================================
$ python Ex0.py README.md examples/rotating.csv results/cases/B10.mp4
error: README.md: not a valid NRRD file (Invalid NRRD magic line. Is this an NRRD file?)
-> exit code 2

==================================================================
  B11 missing arguments
==================================================================
$ python Ex0.py data/MRHead.nrrd
usage: Ex0.py [-h] [--fps FPS] [--png-dir PNG_DIR] nrrd csv mp4
Ex0.py: error: the following arguments are required: csv, mp4
-> exit code 2

==================================================================
  B12 plane far too large
==================================================================
$ python Ex0.py data/MRHead.nrrd examples/bad/too_large.csv results/cases/B12.mp4
volume: (256, 256, 130) int16, planes: 1
warning: examples/bad/too_large.csv, line 2: plane too large: legs are 100000.0 voxels long (max 4096) -> error frame
projected 0 planes in 0.000 s (0 per second)
wrote results/cases/B12.mp4
-> exit code 0

==================================================================
  B13 typo in the first line
==================================================================
$ python Ex0.py data/MRHead.nrrd examples/bad/typo_first_line.csv results/cases/B13.mp4
volume: (256, 256, 130) int16, planes: 2
warning: examples/bad/typo_first_line.csv, line 2: not a number: 129x -> error frame
projected 1 planes in 0.001 s (1501 per second)
wrote results/cases/B13.mp4
-> exit code 0

==================================================================
  B14 legs cross (not a trapezoid)
==================================================================
$ python Ex0.py data/MRHead.nrrd examples/bad/legs_cross.csv results/cases/B14.mp4
volume: (256, 256, 130) int16, planes: 1
warning: examples/bad/legs_cross.csv, line 2: the legs cross: a1 must be on the side of b, and a2 on the side of c -> error frame
projected 0 planes in 0.000 s (0 per second)
wrote results/cases/B14.mp4
-> exit code 0

==================================================================
  B15 output folder does not exist
==================================================================
$ python Ex0.py data/MRHead.nrrd examples/rotating.csv no_such_folder/out.mp4
error: no_such_folder/out.mp4: output folder no_such_folder does not exist
-> exit code 2

==================================================================
  B16 bad --fps
==================================================================
$ python Ex0.py data/MRHead.nrrd examples/rotating.csv results/cases/B16.mp4 --fps 0
usage: Ex0.py [-h] [--fps FPS] [--png-dir PNG_DIR] nrrd csv mp4
Ex0.py: error: argument --fps: must be a positive whole number, got 0
-> exit code 2

######## videos that were created ########
results/cases/B1.mp4
results/cases/B12.mp4
results/cases/B13.mp4
results/cases/B14.mp4
results/cases/B2.mp4
results/cases/B3.mp4
results/cases/B4.mp4
results/cases/B5.mp4
results/cases/B6.mp4
results/cases/E1_mixed.mp4
results/cases/E2_partly_outside.mp4
results/cases/E3_fully_outside.mp4
results/cases/G1_rotating.mp4
results/cases/G2_axial_sweep.mp4
results/cases/G3_triangles.mp4
results/cases/G4_mixed.mp4
```
