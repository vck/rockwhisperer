# Rock Whisperer

An automation engine for managing and scaling services across multiple single-board computers (SBCs) using Fabric.

## Overview

Rock Whisperer is designed to help you practice DevOps concepts by automating the deployment and management of services across small SBCs. It uses Fabric to manage SSH connections and deploy lightweight services.

The system includes:
- Go web servers on each SBC
- SQLite databases on each SBC
- A Go-based load balancer that distributes requests between the SBCs
- Automation scripts for deployment and management

## Devices

- hbtx-1: 192.168.1.5
- hbtx-2: 192.168.1.7
- Credentials: root:1234

## Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Test connectivity:
   ```bash
   fab check-connectivity
   ```

## Usage

### List all devices
```bash
fab list-devices
```

### Check connectivity
```bash
fab check-connectivity
```

### Deploy services

Deploy Go web server:
```bash
fab deploy-webserver
```

Deploy SQLite database:
```bash
fab deploy-database
```

Deploy load balancer:
```bash
fab deploy-loadbalancer
```

Deploy everything:
```bash
fab deploy-webserver deploy-database deploy-loadbalancer
```

### Manage services

Check service status:
```bash
fab status
```

Start services:
```bash
fab start-services
```

Stop services:
```bash
fab stop-services
```

Restart services:
```bash
fab restart-services
```

### Scaling

Scale up services:
```bash
fab scale-up
```

Scale down services:
```bash
fab scale-down
```

## Services

### Go Web Server
- Port: 8080
- Access: http://[device-ip]:8080
- Service name: rock-whisperer.service

### SQLite Database
- Location: /root/rock-whisperer/db/app.db
- Sample tables: metrics, logs

### Load Balancer
- Port: 8000
- Access: http://192.168.1.5:8000
- Service name: rock-whisperer-lb.service

## Testing

Test individual web servers:
```bash
curl http://192.168.1.5:8080
curl http://192.168.1.7:8080
```

Test load balancer:
```bash
curl http://192.168.1.5:8000
```

Test load balancing with multiple requests:
```bash
for i in {1..10}; do curl -s http://192.168.1.5:8000; done
```

## Architecture

The system uses Fabric to manage SSH connections to all devices. Services are deployed as systemd services for easy management and automatic restarts. A Go-based load balancer distributes requests between the web servers using round-robin load balancing with health checks.