# DipBot Backend Deployment Guide

## Table of Contents

1. [Overview](#overview)
2. [Prerequisites](#prerequisites)
3. [Production Environment Setup](#production-environment-setup)
4. [Container Deployment](#container-deployment)
5. [Kubernetes Deployment](#kubernetes-deployment)
6. [Database Setup](#database-setup)
7. [Environment Variables](#environment-variables)
8. [SSL/TLS Configuration](#ssltls-configuration)
9. [Load Balancing](#load-balancing)
10. [Monitoring & Observability](#monitoring--observability)
11. [Backup & Recovery](#backup--recovery)
12. [Security Hardening](#security-hardening)
13. [Troubleshooting](#troubleshooting)

## Overview

This guide covers deploying DipBot backend to production environments. The recommended deployment uses:

- **Container orchestration**: Kubernetes or Docker Swarm
- **Database**: PostgreSQL 15+ with read replicas
- **Cache**: Redis Cluster
- **Load balancer**: NGINX or cloud ALB
- **Monitoring**: Prometheus + Grafana
- **Logging**: ELK Stack or cloud logging

## Prerequisites

### Infrastructure Requirements

**Minimum Production Setup:**
- **CPU**: 4 cores per instance
- **Memory**: 8GB RAM per instance
- **Storage**: 100GB SSD (database), 20GB (application)
- **Network**: 1Gbps bandwidth

**Recommended Production Setup:**
- **CPU**: 8 cores per instance
- **Memory**: 16GB RAM per instance
- **Storage**: 500GB SSD (database), 50GB (application)
- **Network**: 10Gbps bandwidth

### Software Requirements

- Docker 20.10+
- Kubernetes 1.25+ (if using K8s)
- PostgreSQL 15+
- Redis 7+
- NGINX 1.20+

### Cloud Providers

**AWS:**
- EKS (Kubernetes)
- RDS (PostgreSQL)
- ElastiCache (Redis)
- ALB (Load Balancer)
- CloudWatch (Monitoring)

**Google Cloud:**
- GKE (Kubernetes)
- Cloud SQL (PostgreSQL)
- Memorystore (Redis)
- Cloud Load Balancing
- Cloud Monitoring

**Azure:**
- AKS (Kubernetes)
- Azure Database for PostgreSQL
- Azure Cache for Redis
- Application Gateway
- Azure Monitor

## Production Environment Setup

### 1. Server Preparation

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Create application user
sudo useradd -m -s /bin/bash dipbot
sudo usermod -aG docker dipbot
```

### 2. Application Directory Structure

```bash
sudo mkdir -p /opt/dipbot
sudo chown dipbot:dipbot /opt/dipbot

# Directory structure
/opt/dipbot/
├── app/                    # Application files
├── config/                 # Configuration files
├── logs/                   # Log files
├── backups/               # Database backups
├── ssl/                   # SSL certificates
├── scripts/               # Deployment scripts
└── monitoring/            # Monitoring configs
```

### 3. Environment Configuration

Create production environment file:

```bash
# /opt/dipbot/config/.env.production
ENV=production
DEBUG=false

# Security
SECRET_KEY=your-ultra-secure-secret-key-512-bits
ENCRYPTION_KEY=your-fernet-encryption-key
CORS_ORIGINS=https://dipbot.io,https://app.dipbot.io

# Database
DATABASE_URL=postgresql+asyncpg://dipbot:password@postgres-primary:5432/dipbot_prod
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=30

# Redis
REDIS_URL=redis://redis-cluster:6379/0
REDIS_PASSWORD=your-redis-password

# External APIs
BYBIT_API_KEY=your-production-api-key
BYBIT_API_SECRET=your-production-api-secret
BYBIT_TESTNET=false

# Monitoring
SENTRY_DSN=https://your-sentry-dsn
PROMETHEUS_ENABLED=true

# Rate Limiting
RATE_LIMIT_ENABLED=true
RATE_LIMIT_REDIS_URL=redis://redis-cluster:6379/1
```

## Container Deployment

### 1. Docker Compose Production

```yaml
# docker-compose.production.yml
version: '3.9'

services:
  backend:
    image: dipbot/backend:latest
    restart: unless-stopped
    environment:
      - ENV=production
    env_file:
      - .env.production
    ports:
      - "8000:8000"
    volumes:
      - ./logs:/app/logs
      - ./config:/app/config:ro
    depends_on:
      - postgres
      - redis
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/api/v1/health"]
      interval: 30s
      timeout: 10s
      retries: 3
    deploy:
      replicas: 3
      resources:
        limits:
          cpus: '2.0'
          memory: 4G
        reservations:
          cpus: '1.0'
          memory: 2G

  postgres:
    image: postgres:15-alpine
    restart: unless-stopped
    environment:
      POSTGRES_DB: dipbot_prod
      POSTGRES_USER: dipbot
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./backups:/backups
    ports:
      - "5432:5432"
    command: |
      postgres
        -c max_connections=200
        -c shared_buffers=256MB
        -c effective_cache_size=1GB
        -c maintenance_work_mem=64MB
        -c checkpoint_completion_target=0.9
        -c wal_buffers=16MB
        -c default_statistics_target=100

  redis:
    image: redis:7-alpine
    restart: unless-stopped
    command: redis-server --appendonly yes --requirepass ${REDIS_PASSWORD}
    volumes:
      - redis_data:/data
    ports:
      - "6379:6379"

  nginx:
    image: nginx:alpine
    restart: unless-stopped
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./ssl:/etc/nginx/ssl:ro
      - ./logs/nginx:/var/log/nginx
    depends_on:
      - backend

volumes:
  postgres_data:
  redis_data:
```

### 2. NGINX Configuration

```nginx
# nginx/nginx.conf
user nginx;
worker_processes auto;
error_log /var/log/nginx/error.log warn;
pid /var/run/nginx.pid;

events {
    worker_connections 1024;
    use epoll;
    multi_accept on;
}

http {
    include /etc/nginx/mime.types;
    default_type application/octet-stream;
    
    # Logging
    log_format main '$remote_addr - $remote_user [$time_local] "$request" '
                   '$status $body_bytes_sent "$http_referer" '
                   '"$http_user_agent" "$http_x_forwarded_for" '
                   'rt=$request_time uct="$upstream_connect_time" '
                   'uht="$upstream_header_time" urt="$upstream_response_time"';
    
    access_log /var/log/nginx/access.log main;
    
    # Performance
    sendfile on;
    tcp_nopush on;
    tcp_nodelay on;
    keepalive_timeout 65;
    types_hash_max_size 2048;
    
    # Gzip compression
    gzip on;
    gzip_vary on;
    gzip_min_length 10240;
    gzip_proxied expired no-cache no-store private must-revalidate auth;
    gzip_types text/plain text/css text/xml text/javascript 
               application/x-javascript application/xml+rss application/json;
    
    # Rate limiting
    limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
    limit_req_zone $binary_remote_addr zone=login:10m rate=1r/s;
    
    # Upstream backend
    upstream backend {
        least_conn;
        server backend_1:8000 max_fails=3 fail_timeout=30s;
        server backend_2:8000 max_fails=3 fail_timeout=30s;
        server backend_3:8000 max_fails=3 fail_timeout=30s;
        keepalive 32;
    }
    
    server {
        listen 80;
        server_name dipbot.io www.dipbot.io;
        return 301 https://$server_name$request_uri;
    }
    
    server {
        listen 443 ssl http2;
        server_name dipbot.io www.dipbot.io;
        
        # SSL Configuration
        ssl_certificate /etc/nginx/ssl/dipbot.crt;
        ssl_certificate_key /etc/nginx/ssl/dipbot.key;
        ssl_session_cache shared:SSL:10m;
        ssl_session_timeout 10m;
        ssl_protocols TLSv1.2 TLSv1.3;
        ssl_ciphers ECDHE-RSA-AES128-GCM-SHA256:ECDHE-RSA-AES256-GCM-SHA384;
        ssl_prefer_server_ciphers off;
        
        # Security headers
        add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
        add_header X-Frame-Options DENY always;
        add_header X-Content-Type-Options nosniff always;
        add_header X-XSS-Protection "1; mode=block" always;
        add_header Referrer-Policy "strict-origin-when-cross-origin" always;
        
        # API endpoints
        location /api/ {
            limit_req zone=api burst=20 nodelay;
            
            proxy_pass http://backend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            
            # Timeouts
            proxy_connect_timeout 5s;
            proxy_send_timeout 60s;
            proxy_read_timeout 60s;
            
            # Headers for upstream
            proxy_http_version 1.1;
            proxy_set_header Connection "";
        }
        
        # Auth endpoints (stricter rate limiting)
        location /api/v1/auth/ {
            limit_req zone=login burst=5 nodelay;
            
            proxy_pass http://backend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
        }
        
        # WebSocket endpoints
        location /ws {
            proxy_pass http://backend;
            proxy_http_version 1.1;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection "upgrade";
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            
            # WebSocket timeouts
            proxy_read_timeout 86400s;
            proxy_send_timeout 86400s;
        }
        
        # Health check
        location /health {
            access_log off;
            proxy_pass http://backend/api/v1/health;
        }
    }
}
```

### 3. Deploy Script

```bash
#!/bin/bash
# deploy.sh

set -e

DEPLOY_DIR="/opt/dipbot"
BACKUP_DIR="/opt/dipbot/backups"
APP_IMAGE="dipbot/backend:latest"

echo "🚀 Starting deployment..."

# Create backup
echo "📦 Creating database backup..."
docker-compose exec postgres pg_dump -U dipbot dipbot_prod | gzip > "$BACKUP_DIR/backup_$(date +%Y%m%d_%H%M%S).sql.gz"

# Pull latest images
echo "⬇️ Pulling latest images..."
docker-compose pull

# Update application
echo "🔄 Updating application..."
docker-compose up -d --no-deps backend

# Run migrations
echo "🗄️ Running database migrations..."
docker-compose exec backend alembic upgrade head

# Health check
echo "🏥 Performing health check..."
sleep 10
if curl -f http://localhost:8000/api/v1/health; then
    echo "✅ Deployment successful!"
else
    echo "❌ Health check failed, rolling back..."
    docker-compose rollback
    exit 1
fi

# Cleanup old images
echo "🧹 Cleaning up..."
docker image prune -f

echo "🎉 Deployment completed successfully!"
```

## Kubernetes Deployment

### 1. Namespace and ConfigMap

```yaml
# k8s/namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: dipbot-prod

---
# k8s/configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: dipbot-config
  namespace: dipbot-prod
data:
  ENV: "production"
  DEBUG: "false"
  CORS_ORIGINS: "https://dipbot.io,https://app.dipbot.io"
  PROMETHEUS_ENABLED: "true"
  RATE_LIMIT_ENABLED: "true"
```

### 2. Secrets

```yaml
# k8s/secrets.yaml
apiVersion: v1
kind: Secret
metadata:
  name: dipbot-secrets
  namespace: dipbot-prod
type: Opaque
data:
  # Base64 encoded values
  SECRET_KEY: <base64-encoded-secret>
  DATABASE_URL: <base64-encoded-db-url>
  REDIS_PASSWORD: <base64-encoded-redis-password>
  BYBIT_API_KEY: <base64-encoded-api-key>
  BYBIT_API_SECRET: <base64-encoded-api-secret>
```

### 3. Deployment

```yaml
# k8s/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: dipbot-backend
  namespace: dipbot-prod
spec:
  replicas: 3
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxUnavailable: 1
      maxSurge: 1
  selector:
    matchLabels:
      app: dipbot-backend
  template:
    metadata:
      labels:
        app: dipbot-backend
      annotations:
        prometheus.io/scrape: "true"
        prometheus.io/port: "8000"
        prometheus.io/path: "/metrics"
    spec:
      containers:
      - name: backend
        image: dipbot/backend:latest
        ports:
        - containerPort: 8000
          name: http
        - containerPort: 8001
          name: metrics
        envFrom:
        - configMapRef:
            name: dipbot-config
        - secretRef:
            name: dipbot-secrets
        resources:
          limits:
            cpu: 2000m
            memory: 4Gi
          requests:
            cpu: 1000m
            memory: 2Gi
        livenessProbe:
          httpGet:
            path: /api/v1/health/live
            port: http
          initialDelaySeconds: 30
          periodSeconds: 30
          timeoutSeconds: 5
          failureThreshold: 3
        readinessProbe:
          httpGet:
            path: /api/v1/health/ready
            port: http
          initialDelaySeconds: 5
          periodSeconds: 10
          timeoutSeconds: 3
          failureThreshold: 3
        volumeMounts:
        - name: logs
          mountPath: /app/logs
      volumes:
      - name: logs
        emptyDir: {}
      imagePullSecrets:
      - name: registry-secret
```

### 4. Service and Ingress

```yaml
# k8s/service.yaml
apiVersion: v1
kind: Service
metadata:
  name: dipbot-backend-service
  namespace: dipbot-prod
spec:
  selector:
    app: dipbot-backend
  ports:
  - port: 80
    targetPort: 8000
    name: http
  - port: 8001
    targetPort: 8001
    name: metrics

---
# k8s/ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: dipbot-ingress
  namespace: dipbot-prod
  annotations:
    kubernetes.io/ingress.class: nginx
    cert-manager.io/cluster-issuer: letsencrypt-prod
    nginx.ingress.kubernetes.io/rate-limit: "100"
    nginx.ingress.kubernetes.io/rate-limit-window: "1m"
spec:
  tls:
  - hosts:
    - api.dipbot.io
    secretName: dipbot-tls
  rules:
  - host: api.dipbot.io
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: dipbot-backend-service
            port:
              number: 80
```

### 5. Horizontal Pod Autoscaler

```yaml
# k8s/hpa.yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: dipbot-backend-hpa
  namespace: dipbot-prod
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: dipbot-backend
  minReplicas: 3
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
  behavior:
    scaleUp:
      stabilizationWindowSeconds: 60
      policies:
      - type: Percent
        value: 50
        periodSeconds: 60
    scaleDown:
      stabilizationWindowSeconds: 300
      policies:
      - type: Percent
        value: 10
        periodSeconds: 60
```

## Database Setup

### 1. PostgreSQL Configuration

```sql
-- postgresql.conf optimizations
max_connections = 200
shared_buffers = 256MB
effective_cache_size = 1GB
maintenance_work_mem = 64MB
checkpoint_completion_target = 0.9
wal_buffers = 16MB
default_statistics_target = 100
random_page_cost = 1.1
effective_io_concurrency = 200

-- Enable logging
log_destination = 'stderr'
logging_collector = on
log_directory = 'log'
log_filename = 'postgresql-%Y-%m-%d_%H%M%S.log'
log_truncate_on_rotation = on
log_rotation_age = 1d
log_rotation_size = 100MB
log_min_duration_statement = 1000
log_checkpoints = on
log_connections = on
log_disconnections = on
log_lock_waits = on
```

### 2. Read Replicas

```yaml
# docker-compose.yml addition for read replica
postgres-replica:
  image: postgres:15-alpine
  environment:
    PGUSER: replica_user
    POSTGRES_PASSWORD: ${POSTGRES_REPLICA_PASSWORD}
    POSTGRES_MASTER_SERVICE: postgres
  command: |
    bash -c "
    pg_basebackup -h postgres -D /var/lib/postgresql/data -U replica_user -v -P -W
    echo 'standby_mode = on' >> /var/lib/postgresql/data/recovery.conf
    echo 'primary_conninfo = \"host=postgres port=5432 user=replica_user\"' >> /var/lib/postgresql/data/recovery.conf
    postgres
    "
```

### 3. Connection Pooling

```python
# app/core/database.py
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.pool import NullPool
import asyncio

# Production database configuration
class DatabaseConfig:
    def __init__(self):
        self.primary_url = settings.DATABASE_URL
        self.replica_url = settings.DATABASE_REPLICA_URL
        
    def create_engines(self):
        # Write operations
        self.write_engine = create_async_engine(
            self.primary_url,
            pool_size=20,
            max_overflow=30,
            pool_pre_ping=True,
            pool_recycle=3600,
            echo=settings.DEBUG
        )
        
        # Read operations
        self.read_engine = create_async_engine(
            self.replica_url,
            pool_size=10,
            max_overflow=20,
            pool_pre_ping=True,
            pool_recycle=3600,
            echo=settings.DEBUG
        )

# Usage
async def get_write_db():
    async with AsyncSession(db_config.write_engine) as session:
        yield session

async def get_read_db():
    async with AsyncSession(db_config.read_engine) as session:
        yield session
```

## Environment Variables

### Production Environment Variables

```bash
# Core Application
ENV=production
DEBUG=false
LOG_LEVEL=INFO
SECRET_KEY=your-512-bit-secret-key
ENCRYPTION_KEY=your-fernet-encryption-key

# Database
DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/db
DATABASE_REPLICA_URL=postgresql+asyncpg://user:pass@replica:5432/db
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=30
DATABASE_POOL_TIMEOUT=30
DATABASE_POOL_RECYCLE=3600

# Redis
REDIS_URL=redis://redis-cluster:6379/0
REDIS_PASSWORD=your-redis-password
REDIS_MAX_CONNECTIONS=50
REDIS_RETRY_ON_TIMEOUT=true

# Security
CORS_ORIGINS=https://dipbot.io,https://app.dipbot.io
ALLOWED_HOSTS=dipbot.io,api.dipbot.io
SECURE_COOKIES=true
CSRF_PROTECTION=true

# Rate Limiting
RATE_LIMIT_ENABLED=true
RATE_LIMIT_STORAGE=redis://redis-cluster:6379/1
RATE_LIMIT_PER_MINUTE=60
RATE_LIMIT_PER_HOUR=1000

# External APIs
BYBIT_API_KEY=your-production-api-key
BYBIT_API_SECRET=your-production-api-secret
BYBIT_TESTNET=false
BYBIT_RATE_LIMIT=10
BYBIT_TIMEOUT=30

# Monitoring & Observability
SENTRY_DSN=https://your-sentry-dsn
SENTRY_ENVIRONMENT=production
SENTRY_TRACES_SAMPLE_RATE=0.1
PROMETHEUS_ENABLED=true
METRICS_PORT=8001

# Logging
LOG_FORMAT=json
LOG_FILE_ENABLED=true
LOG_FILE_PATH=/app/logs
LOG_FILE_MAX_SIZE=100MB
LOG_FILE_BACKUP_COUNT=10

# Email (if using SMTP)
EMAIL_HOST=smtp.mailgun.org
EMAIL_PORT=587
EMAIL_USERNAME=your-email
EMAIL_PASSWORD=your-email-password
EMAIL_USE_TLS=true

# Celery (if using background tasks)
CELERY_BROKER_URL=redis://redis-cluster:6379/2
CELERY_RESULT_BACKEND=redis://redis-cluster:6379/3
CELERY_TASK_SERIALIZER=json
CELERY_RESULT_SERIALIZER=json
CELERY_TIMEZONE=UTC

# Feature Flags
FEATURE_PAPER_TRADING=true
FEATURE_LIVE_TRADING=true
FEATURE_ADVANCED_ANALYTICS=true
FEATURE_API_V2=false

# Backup
BACKUP_ENABLED=true
BACKUP_S3_BUCKET=dipbot-backups
BACKUP_S3_KEY=your-s3-key
BACKUP_S3_SECRET=your-s3-secret
BACKUP_RETENTION_DAYS=30
```

### Environment Validation

```python
# app/core/config.py
from pydantic import BaseSettings, validator
from typing import List, Optional
import secrets

class Settings(BaseSettings):
    ENV: str = "development"
    DEBUG: bool = False
    SECRET_KEY: str
    
    # Database
    DATABASE_URL: str
    DATABASE_REPLICA_URL: Optional[str] = None
    
    # Redis
    REDIS_URL: str
    REDIS_PASSWORD: str
    
    # External APIs
    BYBIT_API_KEY: str
    BYBIT_API_SECRET: str
    BYBIT_TESTNET: bool = True
    
    # Security
    CORS_ORIGINS: List[str] = []
    
    @validator('SECRET_KEY')
    def validate_secret_key(cls, v):
        if len(v) < 32:
            raise ValueError('SECRET_KEY must be at least 32 characters')
        return v
    
    @validator('CORS_ORIGINS', pre=True)
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            return [i.strip() for i in v.split(',')]
        return v
    
    class Config:
        env_file = '.env'
        env_file_encoding = 'utf-8'

settings = Settings()
```

## SSL/TLS Configuration

### 1. Let's Encrypt with Certbot

```bash
# Install Certbot
sudo apt install certbot python3-certbot-nginx

# Obtain certificate
sudo certbot --nginx -d dipbot.io -d api.dipbot.io

# Auto-renewal
sudo crontab -e
# Add: 0 12 * * * /usr/bin/certbot renew --quiet
```

### 2. SSL Configuration for NGINX

```nginx
# Strong SSL configuration
ssl_protocols TLSv1.2 TLSv1.3;
ssl_ciphers ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384;
ssl_prefer_server_ciphers off;
ssl_session_cache shared:SSL:10m;
ssl_session_timeout 1d;
ssl_session_tickets off;

# HSTS
add_header Strict-Transport-Security "max-age=63072000" always;

# OCSP Stapling
ssl_stapling on;
ssl_stapling_verify on;
ssl_trusted_certificate /etc/nginx/ssl/chain.pem;
resolver 8.8.8.8 8.8.4.4 valid=300s;
resolver_timeout 5s;
```

## Load Balancing

### 1. NGINX Load Balancing

```nginx
upstream backend {
    least_conn;
    server backend-1:8000 weight=3 max_fails=3 fail_timeout=30s;
    server backend-2:8000 weight=3 max_fails=3 fail_timeout=30s;
    server backend-3:8000 weight=2 max_fails=3 fail_timeout=30s;
    keepalive 32;
}

# Health check
location /health {
    access_log off;
    proxy_pass http://backend/api/v1/health;
    proxy_set_header Host $host;
}
```

### 2. AWS Application Load Balancer

```yaml
# ALB Target Group
Resources:
  DipBotTargetGroup:
    Type: AWS::ElasticLoadBalancingV2::TargetGroup
    Properties:
      Name: dipbot-backend-tg
      Protocol: HTTP
      Port: 8000
      VpcId: !Ref VPC
      HealthCheckEnabled: true
      HealthCheckPath: /api/v1/health
      HealthCheckProtocol: HTTP
      HealthCheckIntervalSeconds: 30
      HealthCheckTimeoutSeconds: 5
      HealthyThresholdCount: 2
      UnhealthyThresholdCount: 5
      Matcher:
        HttpCode: '200'
```

## Monitoring & Observability

### 1. Prometheus Configuration

```yaml
# prometheus.yml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

rule_files:
  - "dipbot_rules.yml"

scrape_configs:
  - job_name: 'dipbot-backend'
    static_configs:
      - targets: ['backend:8001']
    metrics_path: /metrics
    scrape_interval: 10s

  - job_name: 'postgres'
    static_configs:
      - targets: ['postgres_exporter:9187']

  - job_name: 'redis'
    static_configs:
      - targets: ['redis_exporter:9121']

alerting:
  alertmanagers:
    - static_configs:
        - targets:
          - alertmanager:9093
```

### 2. Application Metrics

```python
# app/core/metrics.py
from prometheus_client import Counter, Histogram, Gauge, generate_latest
from fastapi import Response

# Metrics
request_count = Counter('http_requests_total', 'Total HTTP requests', ['method', 'endpoint', 'status'])
request_duration = Histogram('http_request_duration_seconds', 'HTTP request duration')
active_connections = Gauge('websocket_connections_active', 'Active WebSocket connections')
bot_count = Gauge('bots_total', 'Total number of bots', ['status'])
trade_count = Counter('trades_total', 'Total trades executed', ['symbol', 'type'])

@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    duration = time.time() - start_time
    
    request_count.labels(
        method=request.method,
        endpoint=request.url.path,
        status=response.status_code
    ).inc()
    
    request_duration.observe(duration)
    return response

@app.get("/metrics")
async def metrics():
    return Response(generate_latest(), media_type="text/plain")
```

### 3. Alerting Rules

```yaml
# dipbot_rules.yml
groups:
- name: dipbot_alerts
  rules:
  - alert: HighErrorRate
    expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.01
    for: 2m
    labels:
      severity: critical
    annotations:
      summary: High error rate detected
      description: "Error rate is {{ $value }} errors per second"
  
  - alert: DatabaseDown
    expr: up{job="postgres"} == 0
    for: 1m
    labels:
      severity: critical
    annotations:
      summary: Database is down
      
  - alert: HighResponseTime
    expr: histogram_quantile(0.95, http_request_duration_seconds) > 1.0
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: High response time
```

### 4. Grafana Dashboard

```json
{
  "dashboard": {
    "title": "DipBot Backend",
    "panels": [
      {
        "title": "Request Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(http_requests_total[5m])",
            "legendFormat": "{{method}} {{endpoint}}"
          }
        ]
      },
      {
        "title": "Response Time",
        "type": "graph",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, http_request_duration_seconds)",
            "legendFormat": "95th percentile"
          }
        ]
      },
      {
        "title": "Error Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(http_requests_total{status=~\"5..\"}[5m])",
            "legendFormat": "5xx errors"
          }
        ]
      }
    ]
  }
}
```

## Backup & Recovery

### 1. Automated Database Backups

```bash
#!/bin/bash
# backup.sh

BACKUP_DIR="/opt/dipbot/backups"
S3_BUCKET="dipbot-backups"
RETENTION_DAYS=30

# Create backup
BACKUP_FILE="dipbot_backup_$(date +%Y%m%d_%H%M%S).sql.gz"
pg_dump -h localhost -U dipbot dipbot_prod | gzip > "$BACKUP_DIR/$BACKUP_FILE"

# Upload to S3
aws s3 cp "$BACKUP_DIR/$BACKUP_FILE" "s3://$S3_BUCKET/database/"

# Clean old backups
find "$BACKUP_DIR" -name "*.sql.gz" -mtime +$RETENTION_DAYS -delete

# Verify backup
if [ $? -eq 0 ]; then
    echo "Backup completed successfully: $BACKUP_FILE"
else
    echo "Backup failed!"
    exit 1
fi
```

### 2. Backup Cron Job

```bash
# Add to crontab
0 2 * * * /opt/dipbot/scripts/backup.sh >> /opt/dipbot/logs/backup.log 2>&1
```

### 3. Recovery Procedure

```bash
#!/bin/bash
# restore.sh

BACKUP_FILE=$1
if [ -z "$BACKUP_FILE" ]; then
    echo "Usage: $0 <backup-file>"
    exit 1
fi

# Stop application
docker-compose stop backend

# Create database backup before restore
pg_dump -h localhost -U dipbot dipbot_prod | gzip > "dipbot_pre_restore_$(date +%Y%m%d_%H%M%S).sql.gz"

# Restore database
gunzip -c "$BACKUP_FILE" | psql -h localhost -U dipbot dipbot_prod

# Run migrations (if needed)
docker-compose run --rm backend alembic upgrade head

# Start application
docker-compose start backend

echo "Restore completed!"
```

## Security Hardening

### 1. Application Security

```python
# app/core/security.py
from fastapi import Request, HTTPException
from fastapi.middleware.base import BaseHTTPMiddleware
import ipaddress

class SecurityMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # IP whitelist check
        client_ip = request.client.host
        if not self.is_ip_allowed(client_ip):
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Rate limiting
        if await self.is_rate_limited(client_ip):
            raise HTTPException(status_code=429, detail="Rate limit exceeded")
        
        # Security headers
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        
        return response
```

### 2. Container Security

```dockerfile
# Use non-root user
FROM python:3.11-slim

RUN groupadd -r dipbot && useradd -r -g dipbot dipbot
RUN mkdir -p /app && chown dipbot:dipbot /app

USER dipbot
WORKDIR /app

# Security updates
RUN apt-get update && apt-get upgrade -y && \
    apt-get clean && rm -rf /var/lib/apt/lists/*

# Remove unnecessary packages
RUN apt-get autoremove -y
```

### 3. Network Security

```yaml
# docker-compose.yml security
services:
  backend:
    networks:
      - app-network
    # No host networking
    # network_mode: host  # DON'T DO THIS
    
  postgres:
    networks:
      - db-network
    # No external ports
    # ports:
    #   - "5432:5432"  # DON'T EXPOSE DATABASE

networks:
  app-network:
    driver: bridge
    internal: false  # Can access internet
  db-network:
    driver: bridge
    internal: true   # Cannot access internet
```

## Troubleshooting

### Common Issues

**1. High Memory Usage**
```bash
# Check memory usage
docker stats

# Analyze memory leaks
docker exec -it backend python -m memory_profiler app/main.py

# Solution: Tune garbage collection
import gc
gc.set_threshold(700, 10, 10)
```

**2. Database Connection Issues**
```bash
# Check connections
docker exec postgres psql -U dipbot -d dipbot_prod -c "SELECT count(*) FROM pg_stat_activity;"

# Check for long-running queries
SELECT pid, now() - pg_stat_activity.query_start AS duration, query 
FROM pg_stat_activity 
WHERE (now() - pg_stat_activity.query_start) > interval '5 minutes';
```

**3. High CPU Usage**
```bash
# Profile CPU usage
docker exec -it backend python -m cProfile -o profile.stats app/main.py

# Analyze profile
python -c "import pstats; pstats.Stats('profile.stats').sort_stats('tottime').print_stats(10)"
```

### Health Check Scripts

```bash
#!/bin/bash
# health_check.sh

# Check application health
if ! curl -f http://localhost:8000/api/v1/health; then
    echo "Application health check failed"
    exit 1
fi

# Check database connectivity
if ! docker exec postgres pg_isready -U dipbot; then
    echo "Database health check failed"
    exit 1
fi

# Check Redis connectivity
if ! docker exec redis redis-cli ping; then
    echo "Redis health check failed"
    exit 1
fi

echo "All health checks passed"
```

### Log Analysis

```bash
# Analyze error logs
docker logs backend 2>&1 | grep ERROR | tail -100

# Monitor real-time logs
docker logs -f backend | grep -E "(ERROR|CRITICAL)"

# Analyze performance
docker logs backend 2>&1 | grep -E "slow query|timeout" | tail -50
```

This deployment guide provides a comprehensive approach to deploying DipBot backend in production environments with proper security, monitoring, and operational procedures.