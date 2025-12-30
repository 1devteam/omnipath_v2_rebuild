# Omnipath Deployment Guide

This guide provides step-by-step instructions for deploying Omnipath v2.0 in various environments.

---

## Table of Contents

1. [Local Development](#local-development)
2. [Production Deployment](#production-deployment)
3. [Kubernetes Deployment](#kubernetes-deployment)
4. [Database Migrations](#database-migrations)
5. [Monitoring Setup](#monitoring-setup)
6. [Backup Strategy](#backup-strategy)

---

## Local Development

### Using Docker Compose

The fastest way to get started with Omnipath for development:

```bash
# Navigate to project directory
cd omnipath-v2

# Copy environment file
cp .env.example .env

# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Manual Setup

For development without Docker:

```bash
# Install PostgreSQL and Redis
# On Ubuntu/Debian:
sudo apt-get install postgresql redis-server

# Create database
sudo -u postgres createdb omnipath
sudo -u postgres psql -c "CREATE USER omnipath WITH PASSWORD 'omnipath';"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE omnipath TO omnipath;"

# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your settings

# Run application
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

---

## Production Deployment

### Prerequisites

- Linux server (Ubuntu 22.04 LTS recommended)
- Python 3.11+
- PostgreSQL 15+ (managed service recommended)
- Redis 7+ (managed service recommended)
- Nginx or similar reverse proxy
- SSL/TLS certificates

### Step 1: Server Setup

```bash
# Update system
sudo apt-get update && sudo apt-get upgrade -y

# Install dependencies
sudo apt-get install -y python3.11 python3.11-venv nginx certbot python3-certbot-nginx

# Create application user
sudo useradd -m -s /bin/bash omnipath
sudo su - omnipath
```

### Step 2: Application Setup

```bash
# Clone repository
git clone https://github.com/ObvexBlackvault/Omnipath-v2.git
cd Omnipath-v2

# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
nano .env
```

### Step 3: Environment Configuration

Edit `.env` with production values:

```env
# Production settings
DEBUG=False
ENVIRONMENT=production
SECRET_KEY=<generate-strong-key>
JWT_SECRET_KEY=<generate-strong-key>

# Database (use managed service)
DATABASE_URL=postgresql://user:pass@db-host:5432/omnipath

# Redis (use managed service)
REDIS_URL=redis://redis-host:6379/0

# CORS (your frontend domain)
CORS_ORIGINS=["https://app.yourdomain.com"]
```

### Step 4: Systemd Service

Create `/etc/systemd/system/omnipath.service`:

```ini
[Unit]
Description=Omnipath API Server
After=network.target postgresql.service redis.service

[Service]
Type=simple
User=omnipath
Group=omnipath
WorkingDirectory=/home/omnipath/Omnipath-v2
Environment="PATH=/home/omnipath/Omnipath-v2/venv/bin"
ExecStart=/home/omnipath/Omnipath-v2/venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port 8000 --workers 4
Restart=always
RestartSec=5s

[Install]
WantedBy=multi-user.target
```

Enable and start:

```bash
sudo systemctl daemon-reload
sudo systemctl enable omnipath
sudo systemctl start omnipath
sudo systemctl status omnipath
```

### Step 5: Nginx Configuration

Create `/etc/nginx/sites-available/omnipath`:

```nginx
upstream omnipath_backend {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name api.yourdomain.com;
    
    # Redirect to HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name api.yourdomain.com;
    
    # SSL certificates (managed by Certbot)
    ssl_certificate /etc/letsencrypt/live/api.yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/api.yourdomain.com/privkey.pem;
    
    # Security headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    
    # Proxy settings
    location / {
        proxy_pass http://omnipath_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Timeouts
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }
    
    # Rate limiting
    limit_req_zone $binary_remote_addr zone=api_limit:10m rate=10r/s;
    limit_req zone=api_limit burst=20 nodelay;
}
```

Enable and restart Nginx:

```bash
sudo ln -s /etc/nginx/sites-available/omnipath /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### Step 6: SSL Certificate

```bash
sudo certbot --nginx -d api.yourdomain.com
```

---

## Kubernetes Deployment

### Prerequisites

- Kubernetes cluster (GKE, EKS, AKS, or self-hosted)
- kubectl configured
- Helm 3+ (optional but recommended)

### Step 1: Create Namespace

```bash
kubectl create namespace omnipath
```

### Step 2: Create Secrets

```bash
# Database credentials
kubectl create secret generic omnipath-db \
  --from-literal=url='postgresql://user:pass@host:5432/omnipath' \
  -n omnipath

# Application secrets
kubectl create secret generic omnipath-secrets \
  --from-literal=secret-key='your-secret-key' \
  --from-literal=jwt-secret-key='your-jwt-secret' \
  -n omnipath
```

### Step 3: Deploy PostgreSQL (if not using managed service)

```yaml
# postgres-deployment.yaml
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: postgres
  namespace: omnipath
spec:
  serviceName: postgres
  replicas: 1
  selector:
    matchLabels:
      app: postgres
  template:
    metadata:
      labels:
        app: postgres
    spec:
      containers:
      - name: postgres
        image: postgres:15-alpine
        env:
        - name: POSTGRES_DB
          value: omnipath
        - name: POSTGRES_USER
          value: omnipath
        - name: POSTGRES_PASSWORD
          valueFrom:
            secretKeyRef:
              name: omnipath-db
              key: password
        ports:
        - containerPort: 5432
        volumeMounts:
        - name: postgres-storage
          mountPath: /var/lib/postgresql/data
  volumeClaimTemplates:
  - metadata:
      name: postgres-storage
    spec:
      accessModes: [ "ReadWriteOnce" ]
      resources:
        requests:
          storage: 20Gi
---
apiVersion: v1
kind: Service
metadata:
  name: postgres
  namespace: omnipath
spec:
  ports:
  - port: 5432
  selector:
    app: postgres
```

### Step 4: Deploy Application

```yaml
# omnipath-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: omnipath-backend
  namespace: omnipath
spec:
  replicas: 3
  selector:
    matchLabels:
      app: omnipath-backend
  template:
    metadata:
      labels:
        app: omnipath-backend
    spec:
      containers:
      - name: backend
        image: your-registry/omnipath:v2.0.0
        ports:
        - containerPort: 8000
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: omnipath-db
              key: url
        - name: SECRET_KEY
          valueFrom:
            secretKeyRef:
              name: omnipath-secrets
              key: secret-key
        - name: ENVIRONMENT
          value: "production"
        resources:
          requests:
            memory: "512Mi"
            cpu: "500m"
          limits:
            memory: "1Gi"
            cpu: "1000m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: omnipath-backend
  namespace: omnipath
spec:
  type: LoadBalancer
  ports:
  - port: 80
    targetPort: 8000
  selector:
    app: omnipath-backend
```

Apply configurations:

```bash
kubectl apply -f postgres-deployment.yaml
kubectl apply -f omnipath-deployment.yaml
```

---

## Database Migrations

### Using Alembic

Initialize Alembic (first time only):

```bash
alembic init alembic
```

Create migration:

```bash
alembic revision --autogenerate -m "Description of changes"
```

Apply migrations:

```bash
# Upgrade to latest
alembic upgrade head

# Downgrade one version
alembic downgrade -1

# View current version
alembic current
```

---

## Monitoring Setup

### Prometheus

The application exposes metrics at `/metrics` endpoint.

Configure Prometheus to scrape:

```yaml
scrape_configs:
  - job_name: 'omnipath'
    static_configs:
      - targets: ['api.yourdomain.com:8000']
```

### Grafana Dashboard

Import the provided Grafana dashboard from `docs/grafana-dashboard.json`.

Key metrics:
- Request rate
- Response time
- Error rate
- Agent execution count
- Active agents
- Database connections

---

## Backup Strategy

### Database Backups

Automated daily backups:

```bash
#!/bin/bash
# /usr/local/bin/backup-omnipath-db.sh

BACKUP_DIR="/backups/omnipath"
DATE=$(date +%Y%m%d_%H%M%S)
FILENAME="omnipath_backup_$DATE.sql.gz"

pg_dump -h localhost -U omnipath omnipath | gzip > "$BACKUP_DIR/$FILENAME"

# Keep only last 30 days
find $BACKUP_DIR -name "omnipath_backup_*.sql.gz" -mtime +30 -delete
```

Add to crontab:

```bash
0 2 * * * /usr/local/bin/backup-omnipath-db.sh
```

### Audit Log Backups

Archive audit logs monthly:

```bash
# Export to S3 or similar
pg_dump -h localhost -U omnipath -t audit_logs omnipath | \
  gzip | \
  aws s3 cp - s3://your-bucket/audit-logs/$(date +%Y%m).sql.gz
```

---

## Troubleshooting

### Check Application Logs

```bash
# Systemd
sudo journalctl -u omnipath -f

# Docker
docker-compose logs -f backend

# Kubernetes
kubectl logs -f deployment/omnipath-backend -n omnipath
```

### Database Connection Issues

```bash
# Test connection
psql -h localhost -U omnipath -d omnipath

# Check connections
SELECT * FROM pg_stat_activity WHERE datname = 'omnipath';
```

### Performance Issues

```bash
# Check resource usage
htop

# Database query performance
EXPLAIN ANALYZE SELECT ...;

# Redis info
redis-cli INFO
```

---

## Security Checklist

- [ ] Strong SECRET_KEY and JWT_SECRET_KEY
- [ ] SSL/TLS certificates installed
- [ ] Firewall configured (only 80, 443 open)
- [ ] Database not publicly accessible
- [ ] Redis not publicly accessible
- [ ] Regular security updates applied
- [ ] Audit logs monitored
- [ ] Rate limiting enabled
- [ ] CORS properly configured
- [ ] Backup strategy implemented

---

For additional support, contact: support@omnipath.ai
