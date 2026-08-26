from pathlib import Path

from pyspark.sql import functions as F
from pyspark.sql.window import Window

from src.utils.config import load_config
from src.utils.spark_session import get_spark


def run() -> None:
    cfg = load_config()
    spark = get_spark()
    silver = Path(cfg["paths"]["silver"])
    gold = Path(cfg["paths"]["gold"])

    vendas = spark.read.parquet(str(silver / "vendas"))

    fact = vendas.select(
        "venda_id",
        "data",
        "ano",
        "mes",
        "loja_id",
        "loja_nome",
        "cidade",
        "estado",
        "produto_id",
        "produto_nome",
        "categoria",
        "quantidade",
        "preco_unitario",
        "custo_unitario",
        "valor_venda",
        "custo_total",
        "margem",
    )
    fact.write.mode("overwrite").parquet(str(gold / "vendas"))

    kpis_lojas = (
        vendas.groupBy("loja_id", "loja_nome", "cidade", "estado")
        .agg(
            F.round(F.sum("valor_venda"), 2).alias("receita_total"),
            F.round(F.sum("custo_total"), 2).alias("custo_total"),
            F.round(F.sum("margem"), 2).alias("margem_total"),
            F.sum("quantidade").alias("qtd_itens"),
            F.countDistinct("venda_id").alias("qtd_vendas"),
        )
        .withColumn(
            "margem_pct",
            F.round(F.col("margem_total") / F.col("receita_total"), 4),
        )
        .withColumn(
            "ticket_medio",
            F.round(F.col("receita_total") / F.col("qtd_vendas"), 2),
        )
    )
    kpis_lojas.write.mode("overwrite").parquet(str(gold / "kpis_lojas"))

    por_categoria = (
        vendas.groupBy("ano", "mes", "categoria")
        .agg(
            F.round(F.sum("valor_venda"), 2).alias("receita_total"),
            F.sum("quantidade").alias("qtd_itens"),
        )
        .orderBy("ano", "mes", "categoria")
    )
    por_categoria.write.mode("overwrite").parquet(str(gold / "vendas_por_categoria_mes"))

    ranking = Window.partitionBy(F.lit(1)).orderBy(F.col("receita_total").desc())
    top_produtos = (
        vendas.groupBy("produto_id", "produto_nome", "categoria")
        .agg(
            F.round(F.sum("valor_venda"), 2).alias("receita_total"),
            F.round(F.sum("margem"), 2).alias("margem_total"),
            F.sum("quantidade").alias("qtd_itens"),
        )
        .withColumn("rank", F.row_number().over(ranking))
        .filter(F.col("rank") <= 10)
    )
    top_produtos.write.mode("overwrite").parquet(str(gold / "top_produtos"))

    print(f"Gold vendas: {fact.count()} rows")
    print(f"Gold kpis_lojas: {kpis_lojas.count()} stores")
    print(f"Gold top_produtos: {top_produtos.count()} products")
