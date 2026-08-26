from pathlib import Path

from src.pipeline import run
from src.utils.config import load_config
from src.utils.spark_session import get_spark


def test_gold_marts_are_usable():
    run("all")
    cfg = load_config()
    gold = Path(cfg["paths"]["gold"])
    spark = get_spark()

    kpis = spark.read.parquet(str(gold / "kpis_lojas"))
    vendas = spark.read.parquet(str(gold / "vendas"))
    top = spark.read.parquet(str(gold / "top_produtos"))

    assert kpis.count() >= 1
    assert vendas.count() >= 100
    assert top.count() == 10
    assert kpis.filter("receita_total <= 0").count() == 0
    assert vendas.select("venda_id").distinct().count() == vendas.count()
    assert "São Paulo" in [r.cidade for r in kpis.select("cidade").distinct().collect()]

    spark.stop()
