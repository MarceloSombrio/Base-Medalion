from datetime import datetime, timezone
from pathlib import Path

from pyspark.sql import functions as F

from src.utils.config import load_config
from src.utils.spark_session import get_spark


def run() -> None:
    cfg = load_config()
    spark = get_spark()
    raw_dir = Path(cfg["paths"]["raw"])
    bronze_dir = Path(cfg["paths"]["bronze"])
    ingested_at = datetime.now(timezone.utc).isoformat()

    mapping = {
        "lojas": raw_dir / "lojas.csv",
        "produtos": raw_dir / "produtos.csv",
        "vendas": raw_dir / "vendas.csv",
    }
    for name, csv_path in mapping.items():
        df = (
            spark.read.option("header", True)
            .option("encoding", "UTF-8")
            .csv(str(csv_path))
            .withColumn("_ingested_at", F.lit(ingested_at))
            .withColumn("_source_file", F.lit(csv_path.name))
        )
        out = bronze_dir / name
        df.write.mode("overwrite").parquet(str(out))
        print(f"Bronze {name}: {df.count()} rows -> {out}")
