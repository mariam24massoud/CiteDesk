FROM ollama/ollama:latest AS runtime
RUN mkdir -p /export/lib/ollama && cp -L "$(command -v ollama)" /export/ollama && dir=$(find /usr /lib /opt -type d -path "*/lib/ollama" 2>/dev/null | head -1) && test -n "$dir" && cp -a "$dir"/. /export/lib/ollama/ && rm -rf /export/lib/ollama/cuda* /export/lib/ollama/rocm* /export/lib/ollama/vulkan*
FROM python:3.12-slim AS base
WORKDIR /srv
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/* && useradd -m desk && mkdir data && chown desk data
COPY --from=runtime /export/ollama /usr/local/bin/ollama
COPY --from=runtime /export/lib/ollama /usr/local/lib/ollama
COPY deploy/start.sh /srv/start.sh
ENV OLLAMA_HOST=http://127.0.0.1:11434 OLLAMA_MODELS=/home/desk/models OLLAMA_MAX_LOADED_MODELS=1
USER desk
RUN sh /srv/start.sh preload && rm -f /home/desk/.ollama/id_ed25519*
USER root
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/ app/
USER desk
EXPOSE 8000
CMD ["sh","/srv/start.sh"]
