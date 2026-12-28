#!/usr/bin/env bash
set -euo pipefail

if [ $# -lt 1 ]; then
  echo "Usage: ./submit.sh <script.py>"
  echo "Example: ./submit.sh Session1_mllib_churn.py"
  exit 1
fi

SCRIPT="$1"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ ! -f "$SCRIPT_DIR/$SCRIPT" ]; then
  echo "Error: Script not found at $SCRIPT_DIR/$SCRIPT" >&2
  exit 1
fi

EXTRA_ARGS=(
  --master spark://spark-master:7077
  --executor-memory 512m
  --total-executor-cores 1
)

if [ -f "$SCRIPT_DIR/shared/log4j2.properties" ]; then
  EXTRA_ARGS+=(
    --conf "spark.driver.extraJavaOptions=-Dlog4j2.configurationFile=file:/opt/spark-app/shared/log4j2.properties"
    --conf "spark.executor.extraJavaOptions=-Dlog4j2.configurationFile=file:/opt/spark-app/shared/log4j2.properties"
  )
fi

docker compose -f "$SCRIPT_DIR/docker-compose.yaml" exec -T -e SPARK_SUBMIT=1 spark-master \
  /opt/spark/bin/spark-submit \
  "${EXTRA_ARGS[@]}" \
  "/opt/spark-app/$SCRIPT"
