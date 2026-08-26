# Base-Medalion

Medallion ETL (**Bronze → Silver → Gold**) in PySpark for a fictional grocery chain, **Rede Mercado Horizonte**.

This repo is the engineering layer behind [retail-bi-solution](https://github.com/MarceloSombrio/retail-bi-solution): it turns messy POS extracts into the Parquet marts that BI / an API can read.

```
CSV (raw) → Bronze (raw Parquet) → Silver (clean) → Gold (marts) → Power BI / API
```

It runs in Docker (Python 3.11 + Java 17) so you do not need a local Spark install. PySpark is painful on Python 3.12+ on Windows; the image sidesteps that.

## What each layer does

- **Raw** — `lojas.csv`, `produtos.csv`, `vendas.csv` generated with intentional mess (comma decimals, duplicates, null SKUs, inconsistent city casing).
- **Bronze** — CSVs dumped to Parquet as-is, plus `_ingested_at` / `_source_file`.
- **Silver** — typed, trimmed, deduplicated. `vendas` is enriched with store/product attributes and `valor_venda` / `margem`, partitioned by year/month.
- **Gold** — `vendas` and `kpis_lojas` (same grain as the BI API), plus `vendas_por_categoria_mes` and `top_produtos`.

## Project layout

```
config/config.yaml
src/
  ingestion/          # generate_sample_data.py, csv_to_bronze.py
  transformation/     # bronze_to_silver.py, silver_to_gold.py
  utils/
  pipeline.py         # CLI entrypoint
tests/test_pipeline.py
Dockerfile
docker-compose.yml
```

`data/{raw,bronze,silver,gold}` is gitignored and created at runtime.

## Run

```bash
docker compose build
docker compose run --rm lakehouse                 # full pipeline
docker compose run --rm lakehouse --stage gold    # seed | bronze | silver | gold
docker compose run --rm tests
```

Gold Parquet lands in `data/gold/` and can be read from DuckDB, Pandas, Polars, or Power BI.

```bash
pip install duckdb
python -c "import duckdb; print(duckdb.sql(\"select * from 'data/gold/kpis_lojas/*.parquet' order by receita_total desc\"))"
```

## Pairing with the BI repo

`data/gold/vendas` and `data/gold/kpis_lojas` match the `/vendas` and `/kpis/lojas` payloads in `retail-bi-solution`. Point **Get Data → Folder/Parquet** at those folders and reuse the same model.

## Stack

Python, PySpark, Docker, Parquet, pytest.
