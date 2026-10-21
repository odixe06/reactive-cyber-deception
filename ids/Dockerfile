# Traffic Analyzer (IDS): Snort 2.9 on the mirror port + tcpdump as Post collector.
FROM ubuntu:22.04
ENV DEBIAN_FRONTEND=noninteractive
RUN echo "snort snort/address_range string 10.0.0.0/24" | debconf-set-selections \
    && echo "snort snort/interface string ids0" | debconf-set-selections \
    && apt-get update && apt-get install -y --no-install-recommends snort tcpdump iproute2 procps \
    && rm -rf /var/lib/apt/lists/*
COPY snort.conf /etc/rcd/snort.conf
COPY rules/ /etc/rcd/rules/
COPY run.sh /usr/local/bin/ids-run
ENTRYPOINT ["/usr/local/bin/ids-run"]
