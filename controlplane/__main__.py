"""Read-only inventory CLI: local harnesses, project runtimes and past product evaluations."""
import argparse
import json
from pathlib import Path
import sys
import tomllib


ROOT = Path(__file__).resolve().parents[1]


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m controlplane")
    groups = p.add_subparsers(dest="group", required=True)
    groups.add_parser("inventory")
    groups.add_parser("runtimes", help="observe versions in the project's mise configuration")
    groups.add_parser("harnesses", help="observe local CLI availability and package metadata")
    groups.add_parser("products", help="show evaluated products and the scope of their qualification")
    return p


def execute(args) -> dict:
    if args.group == "harnesses":
        from .harnesses import inventory
        return inventory()
    if args.group == "runtimes":
        from .runtimes import inventory
        return inventory(ROOT)
    if args.group == "products":
        return json.loads(Path(__file__).with_name("products.json").read_text())
    from .harnesses import inventory as harness_inventory
    project_tools = tomllib.loads((ROOT / "mise.toml").read_text())["tools"]
    return {
        "schema_version": 1,
        "language_runtimes": {"manager": "mise", "project_requests": project_tools},
        "harness_observations": harness_inventory(),
        "runtime_verification": "unverified",
    }


def main() -> int:
    args = parser().parse_args()
    try:
        result = execute(args)
    except (OSError, ValueError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
