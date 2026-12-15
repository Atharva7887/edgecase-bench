# Sandbox image: runs one candidate solution against one task's hidden tests.
# Started with no network, a read-only root, dropped capabilities and CPU/memory/pid limits
# (see src/edgecase_bench/sandbox.py).
FROM python:3.12-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends g++ \
 && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir "pytest==8.3.4"
COPY src/edgecase_bench/runner.py /opt/runner.py
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0
WORKDIR /tmp
