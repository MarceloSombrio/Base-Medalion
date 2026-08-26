from pyspark.sql import SparkSession

from src.utils.config import load_config


def get_spark() -> SparkSession:
    existing = SparkSession.getActiveSession()
    if existing is not None:
        return existing

    cfg = load_config()["spark"]
    spark = (
        SparkSession.builder.appName(cfg["app_name"])
        .master(cfg["master"])
        .config("spark.driver.memory", cfg["driver_memory"])
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.ui.showConsoleProgress", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")
    return spark
