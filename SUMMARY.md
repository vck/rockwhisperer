# Rock Whisperer - Complete Setup Guide

## Overview

Rock Whisperer is a complete automation solution for managing and scaling services across multiple single-board computers (SBCs). It includes:

1. Web servers deployed on each SBC
2. SQLite databases on each SBC
3. A load balancer that distributes requests between the SBCs
4. Automation scripts for deployment and management

## Architecture

```
                    +------------------+
                    |  Load Balancer   |
                    |   (hbtx-1:8000)  |
                    +------------------+
                              |
                    +---------+---------+
                    |                   |
          +---------v---------+ +-------v----------+
          |  Web Server       | |  Web Server      |
          |  (hbtx-1:8080)    | |  (hbtx-2:8080)   |
          +-------------------+ +------------------+
          |  SQLite Database  | |  SQLite Database |
          |  (/root/rock-     | |  (/root/rock-    |
          |   whisperer/db)   | |   whisperer/db)  |
          +-------------------+ +------------------+
```

## Devices

- **hbtx-1**: 192.168.1.5
- **hbtx-2**: 192.168.1.7
- Credentials: root:1234

## Services Deployed

### Go Web Servers
- **Port**: 8080
- **Service Name**: rock-whisperer.service
- **Location**: /root/rock-whisperer/webserver
- **Access**: http://[device-ip]:8080

### SQLite Databases
- **Location**: /root/rock-whisperer/db/app.db
- **Tables**: 
  - metrics (cpu_usage, memory_usage)
  - logs (message)

### Load Balancer
- **Port**: 8000
- **Service Name**: rock-whisperer-lb.service
- **Location**: /root/rock-whisperer/load_balancer
- **Access**: http://192.168.1.5:8000

## Management Commands

All management commands are executed from the Rock Whisperer directory on your host machine.

### Basic Commands

```bash
# List all devices
fab list-devices

# Check connectivity to all devices
fab check-connectivity

# Check status of all services
fab status
```

### Deployment Commands

```bash
# Deploy Go web servers to all devices
fab deploy-webserver

# Deploy SQLite databases to all devices
fab deploy-database

# Deploy load balancer to hbtx-1
fab deploy-loadbalancer

# Deploy everything
fab deploy-webserver deploy-database deploy-loadbalancer
```

### Service Management Commands

```bash
# Start all web server services
fab start-services

# Stop all web server services
fab stop-services

# Restart all web server services
fab restart-services
```

### Scaling Commands

```bash
# Scale up services (restart with optimized settings)
fab scale-up

# Scale down services (restart with optimized settings)
fab scale-down
```

## Testing the Setup

### Test Individual Web Servers

```bash
# Test hbtx-1 web server
curl http://192.168.1.5:8080

# Test hbtx-2 web server
curl http://192.168.1.7:8080
```

### Test Load Balancer

```bash
# Test load balancer (distributes requests between both servers)
curl http://192.168.1.5:8000

# Test multiple requests to see load balancing in action
for i in {1..10}; do curl -s http://192.168.1.5:8000; done
```

## How It Works

1. **Web Servers**: Lightweight Go web servers are deployed to each SBC, listening on port 8080.

2. **Databases**: SQLite databases are deployed to each SBC with sample tables for metrics and logs.

3. **Load Balancer**: A Go-based load balancer running on hbtx-1 distributes incoming requests between the web servers using a round-robin algorithm.

4. **Health Checks**: The load balancer periodically checks the health of each web server and only forwards requests to healthy servers.

5. **Service Management**: All services are managed as systemd services for easy start/stop/restart operations.

## Extending the System

You can extend this system by:

1. Adding more SBCs to the DEVICES configuration in fabfile.py
2. Modifying the web server code to serve more complex applications
3. Adding more database tables or using a different database system
4. Enhancing the load balancer with more sophisticated routing algorithms
5. Adding monitoring and alerting capabilities