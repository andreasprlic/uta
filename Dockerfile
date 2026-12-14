FROM ubuntu:22.04 as uta

# set python version and define arguments
ARG python_version="3.10"

# pg_dump refuses to dump a newer server, so the client must be at least the
# server version of the biocommons/uta image (PostgreSQL 17 since uta_20241220).
# Ubuntu 22.04 only ships 14, so use the PostgreSQL apt repository (PGDG).
ARG postgres_client_version="17"

# list and install dependencies
ARG dependencies="python${python_version} python3-dev python3-pip rsync git postgresql-client-${postgres_client_version} tabix"

RUN apt-get update && apt-get install -y ca-certificates curl \
    && install -d /usr/share/postgresql-common/pgdg \
    && curl -fsSL -o /usr/share/postgresql-common/pgdg/apt.postgresql.org.asc https://www.postgresql.org/media/keys/ACCC4CF8.asc \
    && echo "deb [signed-by=/usr/share/postgresql-common/pgdg/apt.postgresql.org.asc] https://apt.postgresql.org/pub/repos/apt jammy-pgdg main" > /etc/apt/sources.list.d/pgdg.list \
    && apt-get update && apt-get install -y $dependencies && apt-get clean

# install pysam, copy code, and run pip install
RUN ln -s /usr/bin/python3 /usr/bin/python
RUN python -m pip install --upgrade pip
# setuptools 82 removed pkg_resources, which uta, setuptools_scm 1.x and yoyo (via seqrepo) import
RUN pip install --upgrade "setuptools<82"
RUN pip install pysam

WORKDIR /opt/repos/uta/

# Install dependencies
COPY pyproject.toml ./
RUN pip install -e .[dev]

# Install uta package
COPY etc ./etc
COPY misc ./misc
COPY sbin ./sbin
COPY src ./src
RUN pip install -e .

# ---------- #

# UTA test image
FROM uta as uta-test
RUN DEBIAN_FRONTEND=noninteractive apt-get -yq install postgresql
COPY tests ./tests
RUN pip install -e .[test]
RUN useradd uta-tester
RUN chown -R uta-tester .
USER uta-tester
