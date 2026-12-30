# Linux build and test box: stock Postgres 19 (psql, pgbench, reference server), Clang/lld and Blood.
FROM postgres:19
ARG BLOOD=0.0.28
RUN apt-get update && apt-get install -y --no-install-recommends clang lld git curl ca-certificates python3 python3-psycopg procps strace \
 && rm -rf /var/lib/apt/lists/*
RUN cd /tmp && base=https://github.com/anomalyco/blood/releases/download/v$BLOOD \
 && file=blood-$BLOOD-linux-$(dpkg --print-architecture | sed s/amd64/x86_64/).tar.gz \
 && curl -fsSLO $base/$file && curl -fsSLO $base/SHA256SUMS.txt \
 && grep "$file" SHA256SUMS.txt | sha256sum -c - \
 && mkdir -p /opt/blood && tar xzf $file -C /opt/blood \
 && rm blood-* SHA256SUMS.txt
# Ours, built by the release: see scripts/blood.sh.
COPY blood.sh blood.pin /opt/marrow-blood/
RUN export MARROW_BLOOD=/opt/marrow-blood && ln -s "$(bash /opt/marrow-blood/blood.sh)" /opt/marrow-blood/bin && rm -rf /root/.cache/blood
ENV MARROW_BLOOD=/opt/marrow-blood PATH="/opt/marrow-blood/bin:${PATH}"
# For `blood test --tsan` and `--asan`.
RUN apt-get update && apt-get install -y --no-install-recommends libclang-rt-19-dev && rm -rf /var/lib/apt/lists/*
# For `blood profile --sample`, and to count instructions.
RUN apt-get update && apt-get install -y --no-install-recommends linux-perf valgrind && rm -rf /var/lib/apt/lists/*
# For scripts/drivers.sh.
RUN apt-get update && apt-get install -y --no-install-recommends nodejs npm && rm -rf /var/lib/apt/lists/* \
 && npm install --prefix /opt/node --ignore-scripts --no-audit --no-fund pg@8.23.1 pg-cursor@2.22.1
ENV NODE_PATH=/opt/node/node_modules
# For the releases: programs that need no library of the system's.
RUN apt-get update && apt-get install -y --no-install-recommends musl-dev && rm -rf /var/lib/apt/lists/*
