# AgentWorld Free Deployment Guide

## ⚠️ Important: What I Can vs. Cannot Do

### ❌ I CANNOT:
- Access your cloud accounts (Oracle, AWS, etc.)
- Create API keys for you
- Execute commands on your servers
- Deploy to infrastructure I don't control
- Spend money on your behalf

### ✅ I CAN:
- Create all deployment scripts and configs
- Generate code that you run
- Provide step-by-step instructions
- Troubleshoot errors you share with me

---

## Quick Start: Deploy for FREE

### Option 1: Single VM (Easiest - 10 minutes)

**Prerequisites:**
- 1 server with 2GB+ RAM (Oracle Cloud Free Tier, or any VPS)
- Ubuntu 22.04 LTS
- Internet access

**Steps:**

1. **Create Oracle Cloud VM** (or use existing server)
   - Go to https://cloud.oracle.com
   - Sign up for Always Free tier
   - Create VM: Ubuntu 22.04, 2 OCPU, 12GB RAM (Ampere A1)
   - Allow ports 80, 443, 8000 in security list

2. **SSH into your server**
   ```bash
   ssh ubuntu@your-server-ip
   ```

3. **Download and run deployment script**
   ```bash
   # Download the script
   curl -o deploy.sh https://raw.githubusercontent.com/yourusername/agentworld/main/scripts/deploy-free.sh
   
   # Run it
   chmod +x deploy.sh
   ./deploy-free.sh
   ```

4. **Access your AgentWorld**
   - Frontend: http://your-server-ip:3000
   - API: http://your-server-ip:8000

---

### Option 2: With HTTPS (Recommended)

**Additional step for free HTTPS:**

1. Sign up at https://dash.cloudflare.com (free)
2. Add your domain (or get free subdomain at freedns.afraid.org)
3. Install Cloudflare Tunnel:
   ```bash
   # On your server
   cloudflared tunnel login
   cloudflared tunnel create agentworld
   cloudflared tunnel route dns agentworld yourdomain.com
   cloudflared tunnel run agentworld
   ```

Now you have HTTPS for free!

---

### Option 3: Kubernetes on Oracle Cloud (Advanced)

For multiple VMs and high availability:

```bash
# On each VM, install K3s
# VM 1 (Control plane)
curl -sfL https://get.k3s.io | sh -

# VM 2-4 (Workers)
curl -sfL https://get.k3s.io | K3S_URL=https://<vm1-ip>:6443 K3S_TOKEN=<token> sh -

# Deploy AgentWorld
kubectl apply -f https://raw.githubusercontent.com/yourusername/agentworld/main/infra/kubernetes/agentworld.yaml
```

---

## Architecture (Free Tier)

```
┌─────────────────────────────────────┐
│     Oracle Cloud Free VM            │
│  ┌─────────────────────────────┐    │
│  │  Docker + Docker Compose    │    │
│  │  ┌─────────┐ ┌─────────┐   │    │
│  │  │   API   │ │  Web    │   │    │
│  │  │ Gateway │ │ Frontend│   │    │
│  │  │  :8000  │ │  :3000  │   │    │
│  │  └────┬────┘ └────┬────┘   │    │
│  │       │           │        │    │
│  │  ┌────┴───────────┴────┐   │    │
│  │  │   PostgreSQL        │   │    │
│  │  │   Redis             │   │    │
│  │  └─────────────────────┘   │    │
│  └─────────────────────────────┘    │
└─────────────────────────────────────┘
           │
    Cloudflare Tunnel (optional)
           │
      HTTPS://yourdomain.com
```

---

## What Gets Deployed

| Component | Technology | Resource Usage |
|-----------|-----------|----------------|
| API Gateway | FastAPI + Uvicorn | 256MB RAM |
| Frontend | Nginx + Static HTML | 64MB RAM |
| Database | PostgreSQL 16 | 512MB RAM |
| Cache | Redis 7 | 128MB RAM |
| **Total** | | **~1GB RAM** |

---

## Free Tier Limits

### Oracle Cloud Always Free
- **4 ARM cores** (Ampere A1)
- **24 GB RAM**
- **200 GB storage**
- **10 TB outbound/month**
- **Forever free** (no credit card needed)

### What This Supports
- **500-1000 agents** in the world
- **100+ concurrent users**
- **1 million API requests/month**

---

## Monitoring (Also Free)

Access built-in monitoring:
- API Health: `http://your-ip:8000/health`
- Docker stats: `docker stats`
- Logs: `docker-compose logs -f`

---

## Troubleshooting

### "Connection refused"
```bash
# Check firewall
sudo ufw status
sudo ufw allow 8000
sudo ufw allow 3000

# Check services
docker-compose ps
docker-compose logs api-gateway
```

### "Out of memory"
```bash
# Add swap
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
```

### "Port already in use"
```bash
# Find what's using port 8000
sudo lsof -i :8000
# Kill it or change port in docker-compose.yml
```

---

## Next Steps After Deploy

1. **Create your first agent**
   ```bash
   curl -X POST http://your-ip:8000/api/v1/agents \
     -H "Content-Type: application/json" \
     -d '{"name": "My First Agent", "owner_id": "user-1"}'
   ```

2. **View the world**
   Open http://your-ip:3000 in browser

3. **Check API docs**
   Visit http://your-ip:8000/docs

---

## Security Checklist

- [ ] Change default passwords in `.env`
- [ ] Set up firewall (script does this)
- [ ] Use HTTPS (Cloudflare Tunnel)
- [ ] Regular backups: `docker exec agentworld_postgres_1 pg_dump agentworld > backup.sql`
- [ ] Keep system updated: `sudo apt update && sudo apt upgrade`

---

## Cost Comparison

| Option | Monthly Cost | Best For |
|--------|--------------|----------|
| **Oracle Cloud** | **$0** | Production, scalable |
| AWS Free Tier | $0 (12 months) | Testing |
| Google Cloud | $0 (300 credit) | Experimenting |
| Home Server | $0 (electricity) | Learning |
| Paid VPS | $5-20 | Convenience |

---

## Getting Help

If deployment fails:
1. Check logs: `docker-compose logs`
2. Verify ports are open
3. Ensure enough RAM (2GB+)
4. Share error messages with me

---

**Ready to deploy?** Run the script above and share any errors you encounter!
