"""Generate intentionally messy POS extracts for Rede Mercado Horizonte."""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

from src.utils.config import load_config

STORES = [
    ("L01", "  loja centro  ", "SAO PAULO", "sp"),
    ("L02", "Loja Pinheiros", "São Paulo", "SP"),
    ("L03", "loja campinas", "campinas", "Sp"),
    ("L04", "Loja Ribeirão", "RIBEIRAO PRETO", "SP"),
    ("L05", "Loja Savassi", "belo horizonte", "mg"),
    ("L06", "Loja Pampulha", "Belo Horizonte", "MG"),
    ("L07", "loja uberlandia", "Uberlândia", "mg"),
    ("L08", "Loja Santos", "santos", "SP"),
]

PRODUCTS = [
    ("P001", "Água Mineral 500ml", "bebidas", "1,10", "2,50"),
    ("P002", "Refrigerante Cola 2L", "Bebidas", "4,20", "8,90"),
    ("P003", "Suco de Laranja 1L", "BEBIDAS", "3,50", "7,40"),
    ("P004", "Cerveja Pilsen 350ml", "Bebidas", "2,10", "4,50"),
    ("P005", "Café Torrado 500g", "mercearia", "8,00", "16,90"),
    ("P006", "Arroz 5kg", "Mercearia", "12,40", "22,90"),
    ("P007", "Feijão 1kg", "MERCEARIA", "5,10", "9,80"),
    ("P008", "Açúcar 1kg", "Mercearia", "3,20", "5,90"),
    ("P009", "Leite Integral 1L", "laticinios", "3,40", "5,80"),
    ("P010", "Queijo Mussarela 400g", "Laticínios", "11,00", "21,50"),
    ("P011", "Iogurte Natural 170g", "laticinios", "1,80", "3,90"),
    ("P012", "Pão Francês kg", "padaria", "6,00", "12,90"),
    ("P013", "Bolo de Chocolate", "Padaria", "9,50", "18,00"),
    ("P014", "Detergente 500ml", "limpeza", "1,60", "3,49"),
    ("P015", "Sabão em Pó 1kg", "Limpeza", "7,80", "14,90"),
    ("P016", "Papel Higiênico 12un", "limpeza", "8,40", "16,50"),
    ("P017", "Óleo de Soja 900ml", "Mercearia", "4,70", "8,20"),
    ("P018", "Macarrão Espaguete", "mercearia", "2,30", "4,90"),
    ("P019", "Molho de Tomate 340g", "Mercearia", "1,90", "3,80"),
    ("P020", "Biscoito Recheado", "mercearia", "1,50", "3,20"),
]


def generate(n_sales: int | None = None) -> Path:
    cfg = load_config()
    raw_dir = Path(cfg["paths"]["raw"])
    raw_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(cfg["sample"]["seed"])
    n_sales = n_sales or int(cfg["sample"]["n_sales"])

    with (raw_dir / "lojas.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["id", "Nome", "CITY", "uf"])
        writer.writerows(STORES)

    with (raw_dir / "produtos.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["sku", "produto", "CAT", "custo", "preco"])
        writer.writerows(PRODUCTS)

    start = date(2025, 1, 1)
    rows: list[list[str]] = []
    for i in range(1, n_sales + 1):
        store = rng.choice(STORES)
        product = rng.choice(PRODUCTS)
        qty = rng.choice([1, 1, 1, 2, 2, 3, 4, 6])
        day = start + timedelta(days=rng.randint(0, 200))
        sale_id = f"V{i:05d}"
        unit = product[4].replace(",", ".")
        # Some rows keep the Brazilian decimal comma; a few miss SKU or duplicate.
        valor = f"{qty * float(unit):.2f}".replace(".", ",") if rng.random() < 0.7 else f"{qty * float(unit):.2f}"
        sku = "" if rng.random() < 0.02 else product[0]
        rows.append([sale_id, store[0], sku, day.isoformat(), str(qty), valor])

    # Intentional duplicates and a null-key row — Silver has to clean this.
    rows.append(rows[10])
    rows.append(rows[25])
    rows.append(["V99999", "", "P001", "2025-03-01", "1", "2,50"])

    with (raw_dir / "vendas.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["id", "loja", "sku", "dt", "qtd", "valor"])
        writer.writerows(rows)

    print(f"Wrote messy extracts to {raw_dir}")
    return raw_dir
