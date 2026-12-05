import argparse
import time
from pathlib import Path

import numpy as np
from plainmp.ompl_solver import set_random_seed

from .draw import tree_svg
from .scene import OTHER_CANS
from .search import solve


def main() -> None:
    parser = argparse.ArgumentParser(description="Take the blue can out of the fridge.")
    parser.add_argument("--cans", type=int, default=3, choices=range(len(OTHER_CANS) + 1),
                        help="number of other cans on the shelf")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--out", type=Path, default=Path("out/tree.svg"))
    args = parser.parse_args()

    np.random.seed(args.seed)
    set_random_seed(args.seed)
    started = time.time()
    result = solve(OTHER_CANS[: args.cans])
    if result is None:
        raise SystemExit("no solution found; try another --seed")
    print(f"solved in {time.time() - started:.1f} s")
    for number, index in enumerate(result.order, 1):
        print(f"  {number}. move can {index} aside")
    print(f"  {len(result.order) + 1}. take out the blue can")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(tree_svg(result))
    print(f"search tree: {args.out}")


if __name__ == "__main__":
    main()
