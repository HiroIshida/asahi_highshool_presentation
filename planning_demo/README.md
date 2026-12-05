# Planning demo

How to remake the animations of the lecture slides (in Japanese): [REPRODUCE.md](../REPRODUCE.md).

A robot arm takes the blue can out of a fridge, moving other cans aside first.

## Run

Install [uv](https://docs.astral.sh/uv/) and a C++ compiler, then:

```sh
./run.sh                    # 3 cans in the way; opens the search tree in Chrome
./run.sh --cans 2 --seed 1
./run.sh --snapshot         # also save pictures of the fridge and the robot
uv run planning-demo --gif      # also save animations of the arm motion
uv run planning-demo --slides ../public/assets   # remake the animations of the lecture slides
```

Without opening a browser: `uv run planning-demo`.

| Option | Default | Meaning |
| --- | --- | --- |
| `--cans` | 3 | number of other cans on the shelf (0–5) |
| `--seed` | 0 | random seed |
| `--out` | `out/tree.svg` | where to save the search tree |
| `--gif` | off | save `step_*.gif` and `solution.gif` next to the tree (needs EGL) |
| `--slides DIR` | off | write the tree growth record, pictures and videos used by the lecture slides |
| `--snapshot` | off | save `step_*.png` and `steps.png` next to the tree (needs EGL) |

The first run downloads Python packages and the PR2 robot model. Up to three cans
usually take a few seconds; four or more can take minutes or fail.

The same options give the same result every time on the same computer: the random
seed is fixed, and path planning is limited by the number of collision checks, not by time.

## How it works

It searches over which cans to move, in which order, and where to put them. All orders
are in one tree: from each state it chooses the next can, so orders that start alike share
that part.
In the tree, a letter is the can chosen next (青 is the blue can).
Each branch is checked with three computations:

| Mark in the tree | Computation |
| --- | --- |
| ● | path of the arm (motion planning) |
| ○ | grasp pose (inverse kinematics) |
| ■ | path while holding a can upright (leaning at most 20°) |
| × | failure |

The red line is the solution. When replaying it, the arm goes straight from one can to
the next instead of returning home in between. Paths are computed by
[plainmp](https://github.com/HiroIshida/plainmp) and inverse kinematics by
[pr2_ikfast](https://github.com/HiroIshida/pr2_ikfast), without any learned model.
This is a small rewrite of the learning-free planner in
[fridge_demo2025](https://github.com/HiroIshida/fridge_demo2025).
