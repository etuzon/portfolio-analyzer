# Build only from a clean custody-only context (see Dockerfile.dockerignore).
FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates openssl tzdata \
    && rm -rf /var/lib/apt/lists/* && pip install --no-cache-dir boto3==1.42.50
WORKDIR /opt/custody
COPY collector/*.py ./collector/
COPY docs/outlook-acceptance/calendar.json ./collector/calendar.json
USER 62001:62001
ENV PYTHONDONTWRITEBYTECODE=1 AWS_EC2_METADATA_DISABLED=true AWS_CONFIG_FILE=/control/aws-config AWS_SHARED_CREDENTIALS_FILE=/control/aws-credentials
ENTRYPOINT ["python", "-B", "-m", "collector.service"]
