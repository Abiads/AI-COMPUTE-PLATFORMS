FROM apache/spark:4.3.0-python3

USER root
RUN apt-get update && \
    apt-get install -y --no-install-recommends libopenblas0 && \
    rm -rf /var/lib/apt/lists/* && \
    pip install --no-cache-dir --default-timeout=300 numpy pandas pyarrow
USER spark
