from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def load_config() -> dict:
    path = ROOT / "config" / "config.yaml"
    with path.open(encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    for key, rel in list(cfg["paths"].items()):
        cfg["paths"][key] = str(ROOT / rel)
    return cfg
