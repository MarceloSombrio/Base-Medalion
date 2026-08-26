"""CLI: python -m src.pipeline [--stage seed|bronze|silver|gold|all]"""

from __future__ import annotations

import argparse
import sys

from src.ingestion.csv_to_bronze import run as bronze
from src.ingestion.generate_sample_data import generate
from src.transformation.bronze_to_silver import run as silver
from src.transformation.silver_to_gold import run as gold
from src.utils.spark_session import get_spark


STAGES = ("seed", "bronze", "silver", "gold", "all")


def run(stage: str = "all") -> None:
    if stage in {"seed", "all"}:
        generate()
    if stage in {"bronze", "all"}:
        bronze()
    if stage in {"silver", "all"}:
        silver()
    if stage in {"gold", "all"}:
        gold()
    spark = get_spark()
    spark.stop()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Medallion ETL for Rede Mercado Horizonte")
    parser.add_argument(
        "--stage",
        default="all",
        choices=STAGES,
        help="Pipeline stage to run (default: all)",
    )
    args = parser.parse_args(argv)
    run(args.stage)
    return 0


if __name__ == "__main__":
    sys.exit(main())
