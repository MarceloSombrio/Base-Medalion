from pathlib import Path

from pyspark.sql import DataFrame
from pyspark.sql import functions as F

from src.utils.config import load_config
from src.utils.spark_session import get_spark

CITY_FIX = {
    "SAO PAULO": "São Paulo",
    "CAMPINAS": "Campinas",
    "RIBEIRAO PRETO": "Ribeirão Preto",
    "BELO HORIZONTE": "Belo Horizonte",
    "UBERLANDIA": "Uberlândia",
    "SANTOS": "Santos",
}

CATEGORY_FIX = {
    "BEBIDAS": "Bebidas",
    "MERCEARIA": "Mercearia",
    "LATICINIOS": "Laticínios",
    "LATICÍNIOS": "Laticínios",
    "PADARIA": "Padaria",
    "LIMPEZA": "Limpeza",
}


def _br_decimal(col):
    return F.regexp_replace(F.trim(col), ",", ".").cast("double")


def _apply_map(df: DataFrame, col: str, mapping: dict[str, str]) -> DataFrame:
    upper = F.upper(F.trim(F.col(col)))
    mapped = F.initcap(F.trim(F.col(col)))
    for raw, clean in mapping.items():
        mapped = F.when(upper == raw, F.lit(clean)).otherwise(mapped)
    return df.withColumn(col, mapped)


def run() -> None:
    cfg = load_config()
    spark = get_spark()
    bronze = Path(cfg["paths"]["bronze"])
    silver = Path(cfg["paths"]["silver"])

    lojas = spark.read.parquet(str(bronze / "lojas")).select(
        F.trim("id").alias("loja_id"),
        F.initcap(F.trim("Nome")).alias("loja_nome"),
        F.trim("CITY").alias("cidade"),
        F.upper(F.trim("uf")).alias("estado"),
    )
    lojas = _apply_map(lojas, "cidade", CITY_FIX)

    produtos = spark.read.parquet(str(bronze / "produtos")).select(
        F.trim("sku").alias("produto_id"),
        F.trim("produto").alias("produto_nome"),
        F.trim("CAT").alias("categoria"),
        _br_decimal("custo").alias("custo_unitario"),
        _br_decimal("preco").alias("preco_unitario"),
    )
    produtos = _apply_map(produtos, "categoria", CATEGORY_FIX)

    vendas = (
        spark.read.parquet(str(bronze / "vendas"))
        .select(
            F.trim("id").alias("venda_id"),
            F.trim("loja").alias("loja_id"),
            F.trim("sku").alias("produto_id"),
            F.to_date("dt").alias("data"),
            F.col("qtd").cast("int").alias("quantidade"),
            _br_decimal("valor").alias("valor_venda"),
        )
        .filter(F.col("venda_id").isNotNull() & (F.col("venda_id") != ""))
        .filter(F.col("loja_id").isNotNull() & (F.col("loja_id") != ""))
        .filter(F.col("produto_id").isNotNull() & (F.col("produto_id") != ""))
        .dropDuplicates(["venda_id"])
    )

    fact = (
        vendas.join(lojas, "loja_id", "inner")
        .join(produtos, "produto_id", "inner")
        .withColumn("custo_total", F.round(F.col("quantidade") * F.col("custo_unitario"), 2))
        .withColumn(
            "valor_venda",
            F.round(
                F.coalesce(F.col("valor_venda"), F.col("quantidade") * F.col("preco_unitario")),
                2,
            ),
        )
        .withColumn("margem", F.round(F.col("valor_venda") - F.col("custo_total"), 2))
        .withColumn("ano", F.year("data"))
        .withColumn("mes", F.month("data"))
    )

    fact.write.mode("overwrite").partitionBy("ano", "mes").parquet(str(silver / "vendas"))
    lojas.write.mode("overwrite").parquet(str(silver / "lojas"))
    produtos.write.mode("overwrite").parquet(str(silver / "produtos"))
    print(f"Silver vendas: {fact.count()} rows -> {silver / 'vendas'}")
