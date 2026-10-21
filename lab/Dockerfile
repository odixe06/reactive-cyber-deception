# Data plane + hosts: OVS (kernel datapath), Mininet, QEMU-KVM, test services.
FROM ubuntu:22.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
        openvswitch-switch mininet iproute2 iputils-ping net-tools kmod ethtool \
        tcpdump tshark iperf3 hping3 python3 python3-pip python3-scapy \
        stunnel4 openssh-server openssh-client nginx-light mosquitto mosquitto-clients \
        curl nghttp2-client \
        qemu-system-x86 qemu-utils genisoimage cloud-image-utils socat \
        procps psmisc ca-certificates \
    && rm -rf /var/lib/apt/lists/*
RUN pip3 install --no-cache-dir psutil==5.9.8 pyyaml==6.0.1 fastapi==0.110.0 uvicorn==0.29.0 paho-mqtt==1.6.1 h2==4.1.0 httpx==0.27.0
WORKDIR /work
COPY entrypoint.sh /usr/local/bin/lab-entrypoint
ENTRYPOINT ["/usr/local/bin/lab-entrypoint"]
CMD ["sleep", "infinity"]
