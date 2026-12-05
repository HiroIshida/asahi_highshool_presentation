# Planning demo

A robot arm takes the blue can out of a fridge, moving other cans aside first.

## Run

Install [uv](https://docs.astral.sh/uv/) and a C++ compiler, then:

```sh
./run.sh                    # 3 cans in the way; opens the search tree in Chrome
./run.sh --cans 2 --seed 1
```

Without opening a browser: `uv run planning-demo`.

| Option | Default | Meaning |
| --- | --- | --- |
| `--cans` | 3 | number of other cans on the shelf (0–5) |
| `--seed` | 0 | random seed |
| `--out` | `out/tree.svg` | where to save the search tree |

The first run downloads Python packages and the PR2 robot model. Up to three cans
usually take a few seconds; four or more can take minutes or fail.

## How it works

It searches over which cans to move, in which order, and where to put them.
Each branch is checked with three computations:

| Mark in the tree | Computation |
| --- | --- |
| ● | path of the arm (motion planning) |
| ○ | grasp pose (inverse kinematics) |
| ■ | path while holding a can |
| × | failure |

The red line is the solution. Paths are computed by
[plainmp](https://github.com/HiroIshida/plainmp) and inverse kinematics by
[pr2_ikfast](https://github.com/HiroIshida/pr2_ikfast), without any learned model.
This is a small rewrite of the learning-free planner in
[fridge_demo2025](https://github.com/HiroIshida/fridge_demo2025).
