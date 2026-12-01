#!/usr/bin/env bash
# Safely deploy a pre-built Horilla HR image from AWS ECR onto an existing EC2
# production Compose stack without touching db, redis, or persistent volumes.
#
# Usage:
#   ./docker/deploy-ecr.sh <ecr-registry>/<repo>:<tag>
#   # or if HORILLA_IMAGE is already set in .env:
#   ./docker/deploy-ecr.sh

set -euo pipefail

COMPOSE_FILES=(-f docker-compose.yml -f docker-compose.prod.yml -f docker-compose.ecr.yml)
BACKUP_DIR="${BACKUP_DIR:-../horilla-backups}"

if [ ! -f ".env" ]; then
  echo "ERROR: .env file not found in $(pwd). Run this from your Horilla project directory." >&2
  exit 1
fi

# Load .env safely for POSTGRES_DB / POSTGRES_USER / HORILLA_IMAGE defaults
set -a
# shellcheck disable=SC1091
source .env
set +a

IMAGE_URI="${1:-${HORILLA_IMAGE:-}}"
if [ -z "$IMAGE_URI" ]; then
  echo "Usage: $0 <account>.dkr.ecr.<region>.amazonaws.com/<repo>:<tag>" >&2
  echo "Or set HORILLA_IMAGE in .env." >&2
  exit 1
fi

export HORILLA_IMAGE="$IMAGE_URI"

# Parse registry and region from ECR URI (<account>.dkr.ecr.<region>.amazonaws.com/...)
ECR_REGISTRY="${IMAGE_URI%%/*}"
if [[ "$ECR_REGISTRY" =~ ^[0-9]+\.dkr\.ecr\.([a-z0-9-]+)\.amazonaws\.com$ ]]; then
  ECR_REGION="${BASH_REMATCH[1]}"
else
  ECR_REGION="${AWS_REGION:-${AWS_DEFAULT_REGION:-}}"
  if [ -z "$ECR_REGION" ]; then
    echo "ERROR: Could not infer AWS region from '$ECR_REGISTRY'. Set AWS_REGION." >&2
    exit 1
  fi
fi

echo "==> Target image: $HORILLA_IMAGE"
echo "==> ECR registry: $ECR_REGISTRY (region: $ECR_REGION)"

# 1. Pre-deploy PostgreSQL backup (never proceed if backup fails)
mkdir -p "$BACKUP_DIR"
TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
PG_USER="${POSTGRES_USER:-horilla_user}"
PG_DB="${POSTGRES_DB:-horilla_db}"
DUMP_FILE="${BACKUP_DIR}/pre_deploy_${TIMESTAMP}.dump"

echo "==> Creating pre-deploy database backup at $DUMP_FILE..."
docker compose "${COMPOSE_FILES[@]}" exec -T db \
  pg_dump -U "$PG_USER" -F c "$PG_DB" > "$DUMP_FILE"

if [ ! -s "$DUMP_FILE" ]; then
  echo "ERROR: Database backup file '$DUMP_FILE' is empty. Aborting deploy." >&2
  exit 1
fi
echo "==> Backup complete ($(du -h "$DUMP_FILE" | cut -f1))."

# 2. Authenticate to AWS ECR and pull the new image
echo "==> Logging in to AWS ECR..."
aws ecr get-login-password --region "$ECR_REGION" \
  | docker login --username AWS --password-stdin "$ECR_REGISTRY"

echo "==> Pulling $HORILLA_IMAGE..."
docker compose "${COMPOSE_FILES[@]}" pull web scheduler

# 3. Persist HORILLA_IMAGE in .env so future `docker compose` commands remember it
if grep -q '^HORILLA_IMAGE=' .env; then
  sed -i.bak "s|^HORILLA_IMAGE=.*|HORILLA_IMAGE=${HORILLA_IMAGE}|" .env && rm -f .env.bak
else
  printf '\nHORILLA_IMAGE=%s\n' "$HORILLA_IMAGE" >> .env
fi

# 4. Recreate ONLY web and scheduler (db, redis, and all volumes stay untouched)
echo "==> Updating web and scheduler containers..."
docker compose "${COMPOSE_FILES[@]}" up -d --no-deps web scheduler

# 5. Wait for web healthcheck (entrypoint runs migrate + collectstatic --clear)
echo "==> Waiting for web container to become healthy..."
WEB_CID="$(docker compose "${COMPOSE_FILES[@]}" ps -q web)"
for i in $(seq 1 120); do
  STATUS="$(docker inspect --format='{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$WEB_CID" 2>/dev/null || echo "missing")"
  if [ "$STATUS" = "healthy" ]; then
    echo "==> web is healthy!"
    break
  elif [ "$STATUS" = "unhealthy" ]; then
    echo "ERROR: web reported unhealthy. Recent logs:" >&2
    docker compose "${COMPOSE_FILES[@]}" logs --tail=80 web >&2
    exit 1
  fi
  sleep 5
  if [ "$i" -eq 120 ]; then
    echo "ERROR: Timed out waiting for web to become healthy." >&2
    docker compose "${COMPOSE_FILES[@]}" logs --tail=80 web >&2
    exit 1
  fi
done

# 6. Restart nginx so upstream `server web:8000` picks up web's new container IP
echo "==> Restarting nginx to refresh upstream DNS..."
docker compose "${COMPOSE_FILES[@]}" restart nginx

echo "==> Deploy succeeded! Active containers:"
docker compose "${COMPOSE_FILES[@]}" ps
