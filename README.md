# Datalakehouse — Retail BI (Rede Mercado Horizonte)

Study project: a small datalakehouse in PySpark following the medallion architecture (Bronze → Silver → Gold), using the same fictional retail chain as [`retail-bi-solution`](../retail-bi-solution) — Rede Mercado Horizonte.

Idea is to show where the table behind the Power BI dashboard actually comes from. The Gold layer (`vendas` + `kpis_lojas`) ends up in the same shape as the `/vendas` and `/kpis/lojas` endpoints in `retail-bi-solution`. Bronze and Silver simulate the usual path raw POS data takes to get there.

Runs in Docker (Python 3.11 + Java 17) so it's reproducible regardless of what's installed locally — PySpark has issues with Python 3.12+ on Windows, so this sidesteps that.

## Flow

```
CSV (raw) → Bronze (raw parquet) → Silver (clean) → Gold (marts) → Power BI / API
```

- **Raw**: `lojas.csv`, `produtos.csv`, `vendas.csv` — with intentional mess (comma decimals, dupes, nulls, inconsistent casing).
- **Bronze**: CSVs dumped into Parquet as-is, just with ingestion metadata added.
- **Silver**: cleaned, typed, deduplicated. `vendas` gets enriched with store/product attributes and derived columns (`valor_venda`, `margem`, etc.), partitioned by year/month.
- **Gold**: `vendas` and `kpis_lojas` (matches the API endpoints), plus `vendas_por_categoria_mes` and `top_produtos` as extras.

## Structure

```
datalakehouse/
├── config/config.yaml
├── data/{raw,bronze,silver,gold}/   # gitignored
├── src/
│   ├── ingestion/          # generate_sample_data.py, csv_to_bronze.py
│   ├── transformation/     # bronze_to_silver.py, silver_to_gold.py
│   ├── utils/              # config.py, spark_session.py
│   └── pipeline.py         # CLI entrypoint
├── tests/test_pipeline.py
├── Dockerfile
└── docker-compose.yml
```

## Running

```bash
docker compose build
docker compose run --rm lakehouse              # full pipeline
docker compose run --rm lakehouse --stage gold  # or a single stage: seed/bronze/silver/gold
docker compose run --rm tests
```

Output lands in `data/bronze|silver|gold` as Parquet — readable from DuckDB, Pandas, Polars, Power BI, whatever.

```bash
pip install duckdb
python -c "import duckdb; print(duckdb.sql(\"select * from 'data/gold/kpis_lojas/*.parquet' order by receita_total desc\"))"
```

## Power BI

`data/gold/vendas` matches the structure Power BI already reads from the `retail-bi-solution` API, so you can point **Get Data > Folder/Parquet** at `data/gold/vendas` and `data/gold/kpis_lojas` and reuse the same model/DAX — column names were kept compatible.
