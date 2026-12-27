"""
CLI runner for the seed script.

Usage:
  python -m db.seeds.runner                   # insert only (skip existing)
  python -m db.seeds.runner --force           # insert + update existing
  python -m db.seeds.runner --dry-run         # print what would be done

Must be run from the apps/api/ directory so imports resolve correctly.

Example:
  cd d:\\files\\Travel Planner\\apps\\api
  python -m db.seeds.runner
"""

from __future__ import annotations

import argparse
import asyncio
import sys

import structlog

from db.seeds.seeder import run_seed
from db.session import AsyncSessionLocal
from utils.logging import configure_logging

logger = structlog.get_logger(__name__)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Seed the AI Travel Planner catalogue database"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        default=False,
        help="Update existing records (default: skip existing)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=False,
        help="Print seed counts without writing to DB",
    )
    return parser.parse_args()


async def main() -> int:
    configure_logging()
    args = parse_args()

    if args.dry_run:
        from db.seeds.seed_data import ALL_HOTELS, ALL_RESTAURANTS, ALL_ATTRACTIONS
        print("Dry run — no DB writes")
        print(f"  Hotels:      {len(ALL_HOTELS)}")
        print(f"  Restaurants: {len(ALL_RESTAURANTS)}")
        print(f"  Attractions: {len(ALL_ATTRACTIONS)}")
        return 0

    print(f"Seeding catalogue (force={args.force})...")

    async with AsyncSessionLocal() as db:
        result = await run_seed(db, force=args.force)

    print(result)

    if result.errors:
        print(f"\n⚠  {len(result.errors)} error(s):")
        for err in result.errors:
            print(f"   {err}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
