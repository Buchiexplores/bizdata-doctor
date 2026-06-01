# Slim, non-root image for BizDataDoctor.
FROM python:3.12-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Install the package (with MCP extra) from source.
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install ".[mcp]"

# Run as an unprivileged user; mount data read-only at /data.
RUN useradd --create-home --uid 10001 bizdata
USER bizdata
WORKDIR /data

ENTRYPOINT ["bizdata-doctor"]
CMD ["--help"]
