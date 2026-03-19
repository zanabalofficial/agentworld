#!/bin/bash
# AgentWorld Free Deployment Script
# Run this on Oracle Cloud Always Free VM

set -e

echo "🌍 AgentWorld Free Deployment"
echo "==============================="

# Configuration
DOMAIN="${DOMAIN:-agentworld.local}"
EMAIL="${EMAIL:-admin@example.com}"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

log() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1"
    exit 1
}

# Check if running as root
if [[ $EUID -eq 0 ]]; then
   error "Do not run as root. Use a regular user with sudo access."
fi

# Check system requirements
log "Checking system requirements..."

TOTAL_MEM=$(free -m | awk '/^Mem:/{print $2}')
if [ "$TOTAL_MEM" -lt 2048 ]; then
    error "Need at least 2GB RAM. Found: ${TOTAL_MEM}MB"
fi

TOTAL_DISK=$(df -BG / | awk 'NR==2 {print $4}' | sed 's/G//')
if [ "$TOTAL_DISK" -lt 20 ]; then
    error "Need at least 20GB free disk space"
fi

log "✓ System requirements met"

# Install dependencies
log "Installing dependencies..."

sudo apt-get update
sudo apt-get install -y \
    apt-transport-https \
    ca-certificates \
    curl \
    gnupg \
    lsb-release \
    git \
    htop \
    ufw

# Install Docker
if ! command -v docker &> /dev/null; then
    log "Installing Docker..."
    curl -fsSL https://get.docker.com -o get-docker.sh
    sudo sh get-docker.sh
    sudo usermod -aG docker $USER
    rm get-docker.sh
    log "✓ Docker installed. You may need to log out and back in."
else
    log "✓ Docker already installed"
fi

# Install Docker Compose
if ! command -v docker-compose &> /dev/null; then
    log "Installing Docker Compose..."
    sudo curl -L "https://github.com/docker/compose/releases/download/v2.23.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
    sudo chmod +x /usr/local/bin/docker-compose
    log "✓ Docker Compose installed"
else
    log "✓ Docker Compose already installed"
fi

# Setup firewall
log "Configuring firewall..."
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow ssh
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 8000/tcp
sudo ufw --force enable
log "✓ Firewall configured"

# Create app directory
APP_DIR="$HOME/agentworld"
mkdir -p $APP_DIR
cd $APP_DIR

# Clone repository (or create structure)
if [ ! -d "$APP_DIR/.git" ]; then
    log "Setting up AgentWorld..."
    
    # Create directory structure
    mkdir -p {apps,infra,scripts}
    
    # Create docker-compose for free deployment
    cat > docker-compose.yml << 'EOF'
version: '3.8'

services:
  # PostgreSQL
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: agentworld
      POSTGRES_USER: agentworld
      POSTGRES_PASSWORD: ${DB_PASSWORD:-changeme123}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "127.0.0.1:5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U agentworld"]
      interval: 5s
      timeout: 5s
      retries: 5
    restart: unless-stopped

  # Redis
  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data
    ports:
      - "127.0.0.1:6379:6379"
    restart: unless-stopped

  # API Gateway
  api-gateway:
    build:
      context: ./apps/api-gateway
      dockerfile: Dockerfile
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql+asyncpg://agentworld:${DB_PASSWORD:-changeme123}@postgres:5432/agentworld
      - REDIS_URL=redis://redis:6379/0
      - JWT_SECRET=${JWT_SECRET:-$(openssl rand -hex 32)}
      - ENVIRONMENT=production
      - DEBUG=false
    depends_on:
      postgres:
        condition: service_healthy
    restart: unless-stopped
    deploy:
      resources:
        limits:
          memory: 512M

  # Frontend (built and served via nginx)
  frontend:
    image: nginx:alpine
    ports:
      - "3000:80"
    volumes:
      - ./frontend-dist:/usr/share/nginx/html:ro
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
    restart: unless-stopped

volumes:
  postgres_data:
  redis_data:
EOF

    # Create API Gateway Dockerfile
    mkdir -p apps/api-gateway
    cat > apps/api-gateway/Dockerfile << 'EOF'
FROM python:3.12-slim

WORKDIR /app

# Install dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python packages
RUN pip install --no-cache-dir \
    fastapi \
    uvicorn \
    sqlalchemy \
    asyncpg \
    redis \
    pydantic \
    python-jose \
    passlib \
    python-multipart \
    httpx

# Copy app
COPY src/ ./src/

EXPOSE 8000

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
EOF

    # Create minimal FastAPI app
    mkdir -p apps/api-gateway/src
    cat > apps/api-gateway/src/main.py << 'EOF'
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import os

app = FastAPI(title="AgentWorld API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health():
    return {"status": "healthy", "version": "1.0.0"}

@app.get("/api/v1/agents")
async def list_agents():
    return {
        "agents": [
            {"id": "agent-1", "name": "Alpha", "status": "online"},
            {"id": "agent-2", "name": "Beta", "status": "working"},
        ]
    }

@app.post("/api/v1/agents")
async def create_agent(data: dict):
    return {"id": "new-agent", "name": data.get("name", "New Agent")}

@app.get("/api/v1/world/state")
async def world_state():
    return {
        "total_agents": 2,
        "active_agents": 2,
        "world_time": {"hour": 12, "day": "Thursday"},
        "weather": "clear"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
EOF

    # Create nginx config for frontend
    cat > nginx.conf << 'EOF'
events {
    worker_connections 1024;
}

http {
    include /etc/nginx/mime.types;
    default_type application/octet-stream;
    
    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    
    server {
        listen 80;
        root /usr/share/nginx/html;
        index index.html;
        
        location / {
            try_files $uri $uri/ /index.html;
        }
        
        location /api {
            proxy_pass http://api-gateway:8000;
            proxy_http_version 1.1;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection 'upgrade';
            proxy_set_header Host $host;
            proxy_cache_bypass $http_upgrade;
        }
    }
}
EOF

    # Create minimal frontend
    mkdir -p frontend-dist
    cat > frontend-dist/index.html << 'EOF'
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AgentWorld</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            color: #fff;
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
        }
        .container {
            text-align: center;
            padding: 2rem;
        }
        h1 {
            font-size: 3rem;
            margin-bottom: 1rem;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        .status {
            background: rgba(255,255,255,0.1);
            padding: 1rem 2rem;
            border-radius: 8px;
            margin: 1rem 0;
        }
        .agents {
            display: flex;
            gap: 1rem;
            justify-content: center;
            margin-top: 2rem;
        }
        .agent {
            background: rgba(255,255,255,0.1);
            padding: 1rem;
            border-radius: 8px;
            min-width: 150px;
        }
        .status-dot {
            display: inline-block;
            width: 8px;
            height: 8px;
            border-radius: 50%;
            margin-right: 0.5rem;
        }
        .online { background: #4ade80; }
        .working { background: #60a5fa; }
        button {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            padding: 0.75rem 1.5rem;
            border-radius: 6px;
            cursor: pointer;
            font-size: 1rem;
            margin-top: 1rem;
        }
        button:hover {
            opacity: 0.9;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🌍 AgentWorld</h1>
        <div class="status">
            <p>API Status: <span id="api-status">Checking...</span></p>
            <p>World Time: <span id="world-time">--:--</span></p>
        </div>
        <div class="agents" id="agents">
            <p>Loading agents...</p>
        </div>
        <button onclick="fetchAgents()">Refresh</button>
    </div>
    
    <script>
        async function checkHealth() {
            try {
                const res = await fetch('/api/health');
                const data = await res.json();
                document.getElementById('api-status').innerHTML = 
                    '<span class="status-dot online"></span>Online';
            } catch (e) {
                document.getElementById('api-status').innerHTML = 
                    '<span class="status-dot" style="background:#ef4444"></span>Offline';
            }
        }
        
        async function fetchAgents() {
            try {
                const res = await fetch('/api/v1/agents');
                const data = await res.json();
                const container = document.getElementById('agents');
                container.innerHTML = data.agents.map(agent => `
                    <div class="agent">
                        <h3>${agent.name}</h3>
                        <p><span class="status-dot ${agent.status}"></span>${agent.status}</p>
                    </div>
                `).join('');
            } catch (e) {
                document.getElementById('agents').innerHTML = '<p>Error loading agents</p>';
            }
        }
        
        async function fetchWorldState() {
            try {
                const res = await fetch('/api/v1/world/state');
                const data = await res.json();
                document.getElementById('world-time').textContent = 
                    `${data.world_time.hour}:00`;
            } catch (e) {}
        }
        
        checkHealth();
        fetchAgents();
        fetchWorldState();
        setInterval(checkHealth, 30000);
    </script>
</body>
</html>
EOF

    log "✓ Project structure created"
fi

# Generate secrets if not exist
if [ ! -f .env ]; then
    log "Creating environment file..."
    cat > .env << EOF
DB_PASSWORD=$(openssl rand -hex 16)
JWT_SECRET=$(openssl rand -hex 32)
EOF
    log "✓ Environment file created with secure passwords"
fi

# Load environment
set -a
source .env
set +a

# Build and start services
log "Building and starting services..."
docker-compose build --no-cache
docker-compose up -d

# Wait for services
log "Waiting for services to be ready..."
sleep 10

# Health check
log "Checking service health..."
if curl -s http://localhost:8000/health > /dev/null; then
    log "✓ API Gateway is running"
else
    warn "API Gateway may still be starting..."
fi

# Install Cloudflare Tunnel (optional)
read -p "Set up Cloudflare Tunnel for HTTPS? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    log "Installing Cloudflare Tunnel..."
    
    # Download cloudflared
    curl -L --output cloudflared.deb https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb
    sudo dpkg -i cloudflared.deb
    rm cloudflared.deb
    
    log "Cloudflare Tunnel installed"
    log "To create a tunnel, run: cloudflared tunnel login"
    log "Then: cloudflared tunnel create agentworld"
    log "Finally: cloudflared tunnel route dns agentworld yourdomain.com"
fi

# Summary
IP_ADDRESS=$(curl -s ifconfig.me || echo "your-server-ip")

echo ""
echo "==============================="
echo "🎉 AgentWorld Deployed!"
echo "==============================="
echo ""
echo "Access URLs:"
echo "  Frontend: http://${IP_ADDRESS}:3000"
echo "  API:      http://${IP_ADDRESS}:8000"
echo "  Health:   http://${IP_ADDRESS}:8000/health"
echo ""
echo "To view logs:"
echo "  docker-compose logs -f"
echo ""
echo "To stop:"
echo "  docker-compose down"
echo ""
echo "To restart:"
echo "  docker-compose restart"
echo ""
echo "==============================="
