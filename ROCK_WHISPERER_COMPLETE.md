# Rock Whisperer - Complete Documentation

## Overview

Rock Whisperer is a complete automation and monitoring solution for managing multiple single-board computers (SBCs). It provides load balancing, service deployment, and comprehensive observability across a cluster of devices.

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
                    |                   |
          +---------v---------+ +-------v----------+
          |  Telemetry Agent  | |  Telemetry Agent |
          |  (hbtx-1:9100)    | |  (hbtx-2:9100)   |
          +-------------------+ +------------------+
                              |
                    +---------+---------+
                    |                   |
            +-------v------+   +-------v------+
            | Prometheus   |   |   Grafana    |
            | (localhost:  |   | (localhost:  |
            |   9090)      |   |   3000)      |
            +--------------+   +--------------+
```

## Devices

- **hbtx-1**: 192.168.1.5
- **hbtx-2**: 192.168.1.7
- Credentials: root:1234

## Components

### 1. Web Servers

Lightweight Go web servers deployed to each SBC:
- **Port**: 8080
- **Service Name**: rock-whisperer.service
- **Location**: /root/rock-whisperer/webserver
- **Access**: http://[device-ip]:8080

### 2. Load Balancer

Go-based load balancer running on hbtx-1:
- **Port**: 8000
- **Service Name**: rock-whisperer-lb.service
- **Location**: /root/rock-whisperer/load_balancer
- **Access**: http://192.168.1.5:8000

### 3. SQLite Databases

Lightweight databases deployed to each SBC:
- **Location**: /root/rock-whisperer/db/app.db
- **Tables**:
  - metrics (cpu_usage, memory_usage)
  - logs (message)

### 4. Telemetry Agents

Go-based agents that collect and expose system metrics:
- **Port**: 9100
- **Service Name**: rock-whisperer-telemetry.service
- **Location**: /root/rock-whisperer-telemetry/telemetry-agent
- **Metrics Format**: Prometheus-compatible
- **Metrics Collected**:
  - CPU usage percentage
  - Memory usage percentage
  - Disk usage percentage
  - Network RX/TX bytes
  - Temperature (Celsius)
  - System uptime
  - Load average

### 5. Monitoring Stack

#### Prometheus
- **Port**: 9090
- **Container Name**: rock-whisperer-prometheus
- **Configuration**: Scrapes metrics from both SBCs every 10 seconds

#### Grafana
- **Port**: 3000
- **Container Name**: rock-whisperer-grafana
- **Credentials**: admin / rockwhisperer
- **Pre-configured Dashboards**: SBC resource monitoring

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

# Deploy telemetry agents to all devices
fab deploy-telemetry-agent

# Deploy everything
fab deploy-webserver deploy-database deploy-loadbalancer deploy-telemetry-agent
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

## Testing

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

### Test Telemetry Agents

```bash
# Test hbtx-1 telemetry agent
curl http://192.168.1.5:9100/metrics

# Test hbtx-2 telemetry agent
curl http://192.168.1.7:9100/metrics

# Test Prometheus format metrics
curl http://192.168.1.5:9100/metrics/prometheus
```

### Test Monitoring Stack

```bash
# Access Grafana dashboard
open http://localhost:3000

# Access Prometheus
open http://localhost:9090

# Check Prometheus targets
curl http://localhost:9090/api/v1/targets

# Query metrics from Prometheus
curl "http://localhost:9090/api/v1/query?query=rock_whisperer_cpu_usage_percent"
```

## Directory Structure

```
rock-whisperer/
├── ARCHITECTURE.md              # System architecture documentation
├── README.md                    # Project overview and usage instructions
├── SUMMARY.md                   # Complete setup guide
├── fabfile.py                   # Fabric automation scripts
├── requirements.txt             # Python dependencies
├── load_balancer.go             # Load balancer source code
├── telemetry_agent_simple.go    # Telemetry agent source code
├── load_test.py                 # Load testing script
├── docker-compose.yml           # Docker configuration for monitoring stack
├── prometheus.yml               # Prometheus configuration
├── grafana/
│   └── provisioning/
│       ├── datasources/
│       │   └── prometheus.yml   # Grafana datasource configuration
│       └── dashboards/
│           ├── dashboard.yml    # Dashboard provider configuration
│           └── sbc-monitoring.json  # Pre-configured dashboard
```

## Services Management

All services are managed as systemd services on the SBCs for easy start/stop/restart operations:

```bash
# Check service status
systemctl status rock-whisperer.service
systemctl status rock-whisperer-lb.service
systemctl status rock-whisperer-telemetry.service

# Start services
systemctl start rock-whisperer.service
systemctl start rock-whisperer-lb.service
systemctl start rock-whisperer-telemetry.service

# Stop services
systemctl stop rock-whisperer.service
systemctl stop rock-whisperer-lb.service
systemctl stop rock-whisperer-telemetry.service

# Restart services
systemctl restart rock-whisperer.service
systemctl restart rock-whisperer-lb.service
systemctl restart rock-whisperer-telemetry.service
```

## Monitoring Stack Management

The monitoring stack runs in Docker containers:

```bash
# Check container status
docker-compose ps

# View container logs
docker-compose logs prometheus
docker-compose logs grafana

# Restart monitoring stack
docker-compose restart

# Stop monitoring stack
docker-compose down

# Start monitoring stack
docker-compose up -d
```

## Extending the System

You can extend this system by:

1. Adding more SBCs to the DEVICES configuration in fabfile.py
2. Modifying the web server code to serve more complex applications
3. Adding more database tables or using a different database system
4. Enhancing the load balancer with more sophisticated routing algorithms
5. Adding monitoring and alerting capabilities
6. Creating additional Grafana dashboards for specific metrics
7. Implementing automated scaling based on resource usage