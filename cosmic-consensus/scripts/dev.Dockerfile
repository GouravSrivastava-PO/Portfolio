FROM python:3.12-bullseye
COPY ca.crt /usr/local/share/ca-certificates/proxy.crt
RUN update-ca-certificates
ENV PIP_CERT=/etc/ssl/certs/ca-certificates.crt REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt
COPY vendor/ /vendor/
COPY requirements.txt requirements-dev.txt /
RUN pip install -q /vendor/*.whl -r /requirements.txt -r /requirements-dev.txt
WORKDIR /app
