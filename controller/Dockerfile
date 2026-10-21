# SDN Controller / IRS: Ryu 4.34 (last release) needs an old eventlet, hence Python 3.9.
FROM python:3.9-slim
RUN pip install --no-cache-dir "setuptools<58" wheel \
    && pip install --no-cache-dir ryu==4.34 eventlet==0.30.2 pyyaml==6.0.1 scapy==2.5.0
WORKDIR /app
COPY rcd_controller/ /app/rcd_controller/
ENV PYTHONPATH=/app RCD_CONFIG=/etc/rcd/controller.yaml
EXPOSE 6653
CMD ["ryu-manager", "--ofp-tcp-listen-port", "6653", "rcd_controller.app"]
