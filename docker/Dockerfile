FROM ubuntu:24.04

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential cmake perl python3 python3-numpy python3-scipy \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /work
