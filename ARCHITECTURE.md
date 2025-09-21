# Rock Whisperer Automation Engine - Architecture

## Overview
Rock Whisperer is an automation engine designed to manage and scale services across multiple single-board computers (SBCs) via SSH. The system will deploy lightweight Go-based web servers and databases to practice DevOps concepts on resource-constrained devices.

## System Components

### 1. Core Engine (Rock Whisperer)
- Central management system running on the host machine
- SSH connection management for all SBCs
- Deployment orchestration
- Monitoring and scaling capabilities

### 2. Target Devices
- hbtx-1 (192.168.1.5)
- hbtx-2 (192.168.1.7)
- Both accessible via SSH with credentials: root:12345

### 3. Services to Deploy
- **Web Server**: Go-based HTTP server (lightweight, efficient for SBCs)
- **Database**: SQLite (lightweight, serverless, perfect for SBCs)

## Architecture Design

### Connection Management
```
Rock Whisperer Engine
├── SSH Manager
│   ├── Device 1 Connection (hbtx-1)
│   └── Device 2 Connection (hbtx-2)
```

### Deployment Structure
```
Each SBC:
├── Go Web Server (port 8080)
├── SQLite Database (/var/db/app.db)
└── Service Manager (systemd/service script)
```

### Scaling Approach
- Load balancing between devices
- Health checks for each node
- Automatic failover capabilities
- Resource monitoring

## Implementation Plan

1. SSH Connection Management
2. Deployment Scripts (Go web server + SQLite)
3. Service Orchestration
4. Monitoring and Scaling Features