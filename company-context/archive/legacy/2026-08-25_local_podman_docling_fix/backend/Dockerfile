FROM public-docker-grp.nexus.ngine.htd.gov.sg/python:3.13-slim

ARG NGINE_ROOT_CA_CERT

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    SSL_CERT_FILE=/usr/local/share/ca-certificates/ngine-root.crt

RUN rm -f /etc/apt/sources.list.d/* \
    && mkdir -p /etc/apt/sources.list.d /usr/local/share/ca-certificates \
    && printf '%s' "$NGINE_ROOT_CA_CERT" | base64 -d > /usr/local/share/ca-certificates/ngine-root.crt \
    && update-ca-certificates

COPY config/pip.conf /etc/pip.conf
COPY config/debian.sources /etc/apt/sources.list.d/debian.sources

WORKDIR /app

COPY requirements.txt ./

RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir \
        --index-url https://nexus.ngine.htd.gov.sg/repository/public-pypi-pxy/simple/ \
        --trusted-host nexus.ngine.htd.gov.sg \
        -r requirements.txt

COPY app ./app

RUN useradd --create-home --shell /bin/sh appuser \
    && mkdir -p /app/data/evidence_uploads \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
