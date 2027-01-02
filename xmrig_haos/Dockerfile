ARG BUILD_FROM=ghcr.io/home-assistant/amd64-base-debian:bookworm
FROM ${BUILD_FROM} AS builder
ARG TARGETARCH
RUN set -eux; apt-get update; apt-get install -y --no-install-recommends ca-certificates wget tar; \
    case "$TARGETARCH" in \
      amd64) wget -O /tmp/xmrig.tar.gz https://github.com/xmrig/xmrig/releases/download/v6.21.0/xmrig-6.21.0-linux-static-x64.tar.gz; \
        echo 'c5dc12dbb9bb51ea8acf93d6349d5bc7fe5ee11b68d6371c1bbb098e21d0f685  /tmp/xmrig.tar.gz' | sha256sum -c -; \
        tar -xf /tmp/xmrig.tar.gz -C /tmp; cp /tmp/xmrig-6.21.0/xmrig /usr/local/bin/xmrig ;; \
      arm64) apt-get install -y --no-install-recommends build-essential cmake git libuv1-dev libssl-dev libhwloc-dev; \
        git clone --depth 1 --branch v6.21.0 https://github.com/xmrig/xmrig.git /tmp/source; \
        cmake -S /tmp/source -B /tmp/build -DWITH_OPENCL=OFF -DWITH_CUDA=OFF; \
        cmake --build /tmp/build -j2; cp /tmp/build/xmrig /usr/local/bin/xmrig ;; \
      *) exit 1 ;; esac

FROM ${BUILD_FROM}
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates python3 jq libuv1 libssl3 libhwloc15 && rm -rf /var/lib/apt/lists/*
COPY --from=builder /usr/local/bin/xmrig /usr/bin/xmrig
RUN /usr/bin/xmrig --version
COPY rootfs/run.sh /run.sh
COPY rootfs/thermal_guard.py /thermal_guard.py
ENTRYPOINT ["python3", "/thermal_guard.py"]
