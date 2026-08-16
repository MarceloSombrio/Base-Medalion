# Python 3.11 + Java 17: combinação estável e homologada para o PySpark,
# isolada do Python do host (evita o bug conhecido do PySpark com Python 3.12+ no Windows).
# Fixado em "bookworm" (Debian 12): releases mais novos do Debian (ex.: trixie)
# removeram o pacote openjdk-17-jre-headless do repositório.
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
