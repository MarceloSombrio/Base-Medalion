# Python 3.11 + Java 17: a stable combo for PySpark,
# isolated from the host Python (avoids the known PySpark bug with Python 3.12+ on Windows).
# Pinned to "bookworm" (Debian 12): newer Debian releases (e.g. trixie)
# dropped the openjdk-17-jre-headless package from the default repo.
FROM python:3.11-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive \
    JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64 \
    PYSPARK_PYTHON=python3 \
    PYTHONUNBUFFERED=1

RUN apt-get update && \
    apt-get install -y --no-install-recommends openjdk-17-jre-headless procps && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENTRYPOINT ["python", "-m", "src.pipeline"]
CMD ["--stage", "all"]
