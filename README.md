# Datalakehouse — Retail BI (Rede Mercado Horizonte)

Projeto de estudo/portfólio de um **datalakehouse** implementado em Python
com **PySpark**, seguindo a arquitetura **medallion** (Bronze → Silver →
Gold), usando o mesmo domínio de negócio do projeto irmão
[`retail-bi-solution`](../retail-bi-solution): a rede fictícia de varejo
alimentar **Rede Mercado Horizonte**.

A ideia deste projeto é mostrar a "origem" da tabela que já é usada hoje no
Power BI: a camada **Gold** (`vendas` + `kpis_lojas`) chega a um formato
equivalente ao que é servido pelo endpoint `/vendas` e `/kpis/lojas` da API
do `retail-bi-solution`. As camadas **Bronze** e **Silver** simulam o
caminho que dados brutos de PDV normalmente percorrem até virarem esse
produto de dados analítico.

O pipeline roda dentro de um container Docker (Python 3.11 + Java 17), o
que garante que qualquer pessoa consiga clonar o repositório e rodar tudo
igual, independentemente do sistema operacional ou da versão de Python
instalada na máquina.

## Arquitetura

```
                 ┌─────────┐      ┌─────────┐      ┌─────────┐      ┌─────────┐
  CSV (raw)  --> │ Bronze  │ ---> │ Silver  │ ---> │  Gold   │ ---> │ Power BI│
  (origem)       │ (bruto) │      │ (limpo) │      │ (marts) │      │ / API   │
                 └─────────┘      └─────────┘      └─────────┘      └─────────┘
```

- **Raw** (`data/raw/`): três CSVs de origem, como "chegariam" de um
  PDV/ERP de varejo (com sujeiras propositais: preços com vírgula,
  duplicidades, nulos, tipo de movimento com casing inconsistente).
  - `lojas.csv` / `produtos.csv`: cadastros (dimensões).
  - `vendas.csv`: movimentos de venda e devolução (fato).
- **Bronze** (`data/bronze/`): ingestão 1:1 dos três CSVs em Parquet, sem
  transformação de negócio, apenas com metadados técnicos de
  rastreabilidade (`_ingestion_timestamp`, `_source_file`).
- **Silver** (`data/silver/`): dados limpos, tipados, deduplicados. As
  dimensões (`lojas`, `produtos`) são padronizadas; o fato (`vendas`) já
  sai enriquecido com os atributos de loja/produto e com as colunas
  derivadas de negócio (`valor_bruto`, `valor_desconto`, `valor_venda`,
  `valor_impostos`, `custo_total`, `margem`), particionado por ano/mês.
- **Gold** (`data/gold/`): tabelas prontas para consumo em BI:
  - `vendas`: fato de vendas denormalizado — mesma estrutura que já é
    consumida no Power BI via `/vendas` no `retail-bi-solution`.
  - `kpis_lojas`: receita, margem, ticket médio e total de transações por
    loja — equivalente ao endpoint `/kpis/lojas`.
  - `vendas_por_categoria_mes` e `top_produtos`: marts adicionais de apoio.

## Estrutura do projeto

```
datalakehouse/
├── config/
│   └── config.yaml            # caminhos e parâmetros do pipeline
├── data/                      # dados gerados (gitignored, exceto .gitkeep)
│   ├── raw/
│   ├── bronze/
│   ├── silver/
│   └── gold/
├── src/
│   ├── ingestion/
│   │   ├── generate_sample_data.py  # gera os CSVs fictícios (lojas/produtos/vendas)
│   │   └── csv_to_bronze.py         # raw -> bronze
│   ├── transformation/
│   │   ├── bronze_to_silver.py      # bronze -> silver
│   │   └── silver_to_gold.py        # silver -> gold
│   ├── utils/
│   │   ├── config.py                # leitura do config.yaml
│   │   └── spark_session.py         # fábrica de SparkSession
│   └── pipeline.py                  # CLI que orquestra os estágios
├── tests/
│   └── test_pipeline.py             # teste ponta a ponta do pipeline
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## Por que Docker?

O PySpark tem um bug conhecido (worker do executor crasha) em Windows com
Python 3.12+. Para não depender da versão de Python instalada na sua
máquina (nem exigir instalar Java manualmente), todo o pipeline roda
dentro de um container com Python 3.11 + Java 17, que é uma combinação
estável e amplamente usada em produção (é essencialmente o mesmo setup
usado por Databricks, EMR, Dataproc e Synapse).

## Como rodar

Pré-requisito: [Docker Desktop](https://www.docker.com/products/docker-desktop/) instalado e em execução.

```bash
# 1. Construir a imagem
docker compose build

# 2. Rodar o pipeline completo (gera dados de exemplo + bronze + silver + gold)
docker compose run --rm lakehouse

# Ou rodar um estágio específico:
docker compose run --rm lakehouse --stage seed
docker compose run --rm lakehouse --stage bronze
docker compose run --rm lakehouse --stage silver
docker compose run --rm lakehouse --stage gold

# 3. Rodar os testes automatizados
docker compose run --rm tests
```

Os dados gerados ficam em `data/bronze`, `data/silver` e `data/gold` (na
sua máquina, via volume montado), em formato Parquet — dá para abrir com
DuckDB, Pandas, Polars, Power BI, etc.

Exemplo rápido de leitura dos resultados com DuckDB (fora do Docker, sem
precisar de Spark):

```bash
pip install duckdb
python -c "import duckdb; print(duckdb.sql(\"select * from 'data/gold/kpis_lojas/*.parquet' order by receita_total desc\"))"
```

## Conectando no Power BI

A tabela `data/gold/vendas` tem a mesma estrutura usada hoje no dashboard
do `retail-bi-solution` (mesmos campos do endpoint `/vendas`), então dá
para trocar a fonte de dados do Power BI da API para esses arquivos
Parquet sem alterar o modelo/medidas DAX:

1. **Obter dados** > **Pasta** (ou **Parquet**, se sua versão do Power BI
   Desktop já suportar diretamente).
2. Aponte para `data/gold/vendas` e `data/gold/kpis_lojas`.
3. Os relacionamentos e medidas DAX descritos em
   `../retail-bi-solution/docs/api-powerbi-setup.md` continuam válidos,
   já que os nomes de coluna (`loja_id`, `produto_id`, `valor_venda`,
   `margem`, etc.) foram mantidos compatíveis.

## Adaptando para nuvem

A configuração de caminhos (`config/config.yaml` -> `storage.base_path`)
foi feita para trocar de local para nuvem sem alterar código, apenas
configuração:

| Nuvem | `base_path` | Conector Spark necessário |
|---|---|---|
| AWS S3 | `s3a://meu-bucket/retail-bi` | `org.apache.hadoop:hadoop-aws:3.3.4` |
| Azure ADLS Gen2 | `abfss://lakehouse@minhaconta.dfs.core.windows.net/retail-bi` | `org.apache.hadoop:hadoop-azure:3.3.4` |
| GCP Cloud Storage | `gs://meu-bucket/retail-bi` | `com.google.cloud.bigdataoss:gcs-connector:hadoop3-2.2.21` |

Basta definir a variável de ambiente `LAKEHOUSE_BASE_PATH` (ou editar o
YAML) e adicionar o pacote correspondente em
`spark.jars.packages` em `src/utils/spark_session.py`, além das
credenciais de acesso do provedor escolhido.

## Próximos passos sugeridos

- Trocar o Parquet simples por um formato transacional (Delta Lake ou
  Apache Iceberg) para ganhar ACID, time travel e schema evolution.
- Adicionar orquestração (Airflow, Dagster) quando houver mais de uma
  fonte de dados ou necessidade de agendamento.
- Adicionar testes de qualidade de dados (ex: Great Expectations) na
  fronteira bronze -> silver.
- Publicar a Gold em um storage compartilhado (S3/ADLS) e conectar o
  Power BI Service via Dataflow/refresh agendado, eliminando a
  dependência da API local do `retail-bi-solution`.
