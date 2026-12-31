FROM apache/spark:4.3.0-python3

USER root
WORKDIR /app
COPY requirements.txt .
RUN apt-get update && \
    apt-get install -y --no-install-recommends libopenblas0 && \
    rm -rf /var/lib/apt/lists/* && \
    pip install --no-cache-dir -r requirements.txt

COPY . .
USER spark

CMD ["python3", "trainer.py"]
