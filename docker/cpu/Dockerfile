FROM ubuntu:24.04

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    libssl3t64 \
    libstdc++6 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/llama.cpp

COPY llama-b13368-bin-ubuntu-x64.tar.gz /tmp/llama.tar.gz

RUN echo "20bc773e5520fd593df1cd7f51d9845f4b7e565296fbda940db739727358ba83  /tmp/llama.tar.gz" | sha256sum -c - \
    && tar -xzf /tmp/llama.tar.gz \
    && rm /tmp/llama.tar.gz

ENTRYPOINT ["/opt/llama.cpp/llama-b13368/llama-cli"]
