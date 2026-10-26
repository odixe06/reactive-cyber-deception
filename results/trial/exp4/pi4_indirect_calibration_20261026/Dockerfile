FROM rcd/lab:dev
RUN apt-get update -qq && apt-get install -y --no-install-recommends p7zip-full=16.02+dfsg-8 && rm -rf /var/lib/apt/lists/*
ENTRYPOINT ["7zr"]
