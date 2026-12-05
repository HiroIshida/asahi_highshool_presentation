import argparse
import time
from pathlib import Path

import numpy as np
from plainmp.ompl_solver import set_random_seed

from .draw import tree_svg
from .scene import NAMES, OTHER_CANS
from .search import solve


def main() -> None:
    parser = argparse.ArgumentParser(description="Take the blue can out of the fridge.")
    parser.add_argument("--cans", type=int, default=3, choices=range(len(OTHER_CANS) + 1),
                        help="number of other cans on the shelf")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--out", type=Path, default=Path("out/tree.svg"))
    parser.add_argument("--snapshot", action="store_true", help="save pictures of the fridge and the robot")
    parser.add_argument("--slides", type=Path, metavar="DIR",
                        help="also write the pictures and videos used by the lecture slides")
    parser.add_argument("--gif", action="store_true", help="save animations of the arm motion")
    args = parser.parse_args()

    np.random.seed(args.seed)
    set_random_seed(args.seed)
    started = time.time()
    result = solve(OTHER_CANS[: args.cans])
    if result is None:
        raise SystemExit("no solution found; try another --seed")
    print(f"solved in {time.time() - started:.1f} s")
    for number, index in enumerate(result.order, 1):
        print(f"  {number}. move can {NAMES[index]} aside")
    print(f"  {len(result.order) + 1}. take out the blue can")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(tree_svg(result))
    print(f"search tree: {args.out}")
    if args.snapshot:
        from .snapshot import save_snapshots

        print(f"pictures: {save_snapshots(result, args.out.parent)}")
    if args.gif:
        from .snapshot import save_gifs

        print(f"animation: {save_gifs(result, args.out.parent)}")
    if args.slides:
        from .snapshot import save_slide_assets

        print(f"slide assets in {args.slides}: {', '.join(save_slide_assets(result, args.slides))}")


if __name__ == "__main__":
    main()
