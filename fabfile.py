#!/usr/bin/env python3
"""
Rock Whisperer - Fabric-based Automation Framework
Using Fabric to manage and deploy services to multiple SBCs.
"""

from fabric import Connection, Group
from invoke import task
import time

# Device configuration
DEVICES = {
    'hbtx-1': {
        'host': '192.168.1.5',
        'user': 'root',
        'password': '1234'
    },
    'hbtx-2': {
        'host': '192.168.1.7',
        'user': 'root',
        'password': '1234'
    }
}

def get_connections():
    """Create connection objects for all devices"""
    connections = {}
    for name, config in DEVICES.items():
        connections[name] = Connection(
            host=config['host'],
            user=config['user'],
            connect_kwargs={'password': config['password']}
        )
    return connections

def get_group():
    """Create a connection group for all devices"""
    hosts = []
    for name, config in DEVICES.items():
        hosts.append(f"{config['user']}@{config['host']}")
    
    # For now, we'll create a group with the first device's connection
    # and manually manage the others
    return list(get_connections().values())

@task
def list_devices(c):
    """List all configured devices"""
    print("Configured devices:")
    for name, config in DEVICES.items():
        print(f"  {name}: {config['host']}")

@task
def check_connectivity(c):
    """Check SSH connectivity to all devices"""
    print("Checking connectivity to devices...")
    connections = get_connections()
    
    for name, conn in connections.items():
        try:
            result = conn.run('echo "Connected"', hide=True)
            print(f"  ✓ {name} ({DEVICES[name]['host']}): Connected")
        except Exception as e:
            print(f"  ✗ {name} ({DEVICES[name]['host']}): Connection failed - {e}")

@task
def deploy_webserver(c):
    """Deploy a lightweight Go web server to all devices"""
    print("Deploying Go web server to all devices...")
    connections = get_connections()
    
    go_webserver_code = '''
package main

import (
    "fmt"
    "net/http"
    "log"
    "os"
)

func handler(w http.ResponseWriter, r *http.Request) {
    hostname, _ := os.Hostname()
    fmt.Fprintf(w, "Hello from Rock Whisperer on %s!\n", hostname)
}

func main() {
    http.HandleFunc("/", handler)
    log.Println("Server starting on port 8080...")
    log.Fatal(http.ListenAndServe(":8080", nil))
}
'''
    
    for name, conn in connections.items():
        try:
            print(f"  Deploying to {name}...")
            
            # Install Go if not present
            conn.run('which go || (apt update && apt install -y golang)', hide=True)
            
            # Create app directory
            conn.run('mkdir -p /root/rock-whisperer', hide=True)
            
            # Upload Go web server code
            conn.run('cat > /root/rock-whisperer/main.go << "EOF"\n' + go_webserver_code + '\nEOF', hide=True)
            
            # Build the Go application
            conn.run('cd /root/rock-whisperer && go build -o webserver main.go', hide=True)
            
            # Create a simple systemd service file
            service_file = '''
[Unit]
Description=Rock Whisperer Web Server
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/root/rock-whisperer
ExecStart=/root/rock-whisperer/webserver
Restart=always

[Install]
WantedBy=multi-user.target
'''
            
            conn.run('cat > /etc/systemd/system/rock-whisperer.service << "EOF"\n' + service_file + '\nEOF', hide=True)
            
            # Enable and start the service
            conn.run('systemctl daemon-reload', hide=True)
            conn.run('systemctl enable rock-whisperer.service', hide=True)
            conn.run('systemctl restart rock-whisperer.service', hide=True)
            
            print(f"  ✓ {name}: Web server deployed and started")
        except Exception as e:
            print(f"  ✗ {name}: Deployment failed - {e}")

@task
def deploy_database(c):
    """Deploy SQLite database to all devices"""
    print("Deploying SQLite database to all devices...")
    connections = get_connections()
    
    for name, conn in connections.items():
        try:
            print(f"  Deploying to {name}...")
            
            # Install SQLite if not present
            conn.run('which sqlite3 || (apt update && apt install -y sqlite3)', hide=True)
            
            # Create database directory
            conn.run('mkdir -p /root/rock-whisperer/db', hide=True)
            
            # Create a simple database with a sample table
            db_setup = '''
CREATE TABLE IF NOT EXISTS metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_name TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    cpu_usage REAL,
    memory_usage REAL
);

CREATE TABLE IF NOT EXISTS logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    message TEXT
);

INSERT OR IGNORE INTO metrics (device_name, cpu_usage, memory_usage) VALUES 
('hbtx-1', 25.5, 45.2),
('hbtx-2', 30.2, 52.7);
'''
            
            conn.run('cat > /root/rock-whisperer/db/setup.sql << "EOF"\n' + db_setup + '\nEOF', hide=True)
            conn.run('sqlite3 /root/rock-whisperer/db/app.db < /root/rock-whisperer/db/setup.sql', hide=True)
            
            print(f"  ✓ {name}: SQLite database deployed")
        except Exception as e:
            print(f"  ✗ {name}: Database deployment failed - {e}")

@task
def status(c):
    """Check status of services on all devices"""
    print("Checking service status on all devices...")
    connections = get_connections()
    
    for name, conn in connections.items():
        try:
            result = conn.run('systemctl is-active rock-whisperer.service', hide=True)
            status = result.stdout.strip()
            print(f"  {name}: Web server service is {status}")
        except Exception as e:
            print(f"  {name}: Could not determine service status - {e}")
    
    # Check load balancer status on hbtx-1
    try:
        conn = connections['hbtx-1']
        result = conn.run('systemctl is-active rock-whisperer-lb.service', hide=True)
        status = result.stdout.strip()
        print(f"  hbtx-1: Load balancer service is {status}")
    except Exception as e:
        print(f"  hbtx-1: Could not determine load balancer status - {e}")

@task
def deploy_loadbalancer(c):
    """Deploy the Go load balancer to the first device"""
    print("Deploying Go load balancer to hbtx-1...")
    connections = get_connections()
    
    # We'll deploy the load balancer to the first device
    name = 'hbtx-1'
    conn = connections[name]
    
    load_balancer_code = '''
package main

import (
	"fmt"
	"log"
	"net/http"
	"net/http/httputil"
	"net/url"
	"sync"
	"time"
)

// BackendServer represents a backend server
type BackendServer struct {
	URL    *url.URL
	Alive  bool
	mu     sync.RWMutex
}

// SetAlive sets the alive status of the server
func (b *BackendServer) SetAlive(alive bool) {
	b.mu.Lock()
	b.Alive = alive
	b.mu.Unlock()
}

// IsAlive returns true if the server is alive
func (b *BackendServer) IsAlive() bool {
	b.mu.RLock()
	alive := b.Alive
	b.mu.RUnlock()
	return alive
}

// LoadBalancer represents our load balancer
type LoadBalancer struct {
	servers []*BackendServer
	current int
	mu      sync.Mutex
}

// NewLoadBalancer creates a new load balancer
func NewLoadBalancer(servers []string) *LoadBalancer {
	lb := &LoadBalancer{
		servers: make([]*BackendServer, len(servers)),
		current: 0,
	}

	for i, serverURL := range servers {
		url, err := url.Parse(serverURL)
		if err != nil {
			log.Fatal(err)
		}

		lb.servers[i] = &BackendServer{
			URL:   url,
			Alive: true,
		}
	}

	// Start health checks
	go lb.healthCheck()

	return lb
}

// getNextServer returns the next available server using round-robin
func (lb *LoadBalancer) getNextServer() *BackendServer {
	lb.mu.Lock()
	defer lb.mu.Unlock()

	serverCount := len(lb.servers)
	if serverCount == 0 {
		return nil
	}

	// Try to find an alive server
	for i := 0; i < serverCount; i++ {
		server := lb.servers[lb.current%serverCount]
		lb.current++
		if server.IsAlive() {
			return server
		}
	}

	// No alive servers found
	return nil
}

// healthCheck periodically checks the health of all servers
func (lb *LoadBalancer) healthCheck() {
	ticker := time.NewTicker(30 * time.Second)
	defer ticker.Stop()

	for range ticker.C {
		for _, server := range lb.servers {
			alive := lb.pingServer(server.URL.String())
			server.SetAlive(alive)
			status := "alive"
			if !alive {
				status = "dead"
			}
			log.Printf("Server %s is %s", server.URL.String(), status)
		}
	}
}

// pingServer checks if a server is alive
func (lb *LoadBalancer) pingServer(serverURL string) bool {
	client := http.Client{
		Timeout: 5 * time.Second,
	}

	resp, err := client.Get(serverURL)
	if err != nil {
		return false
	}
	defer resp.Body.Close()

	return resp.StatusCode == http.StatusOK
}

// ServeHTTP implements the http.Handler interface
func (lb *LoadBalancer) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	// Get the next available server
	server := lb.getNextServer()
	if server == nil {
		http.Error(w, "No servers available", http.StatusServiceUnavailable)
		return
	}

	// Create reverse proxy
	proxy := httputil.NewSingleHostReverseProxy(server.URL)
	
	// Update the headers to allow for SSL redirection
	r.URL.Host = server.URL.Host
	r.URL.Scheme = server.URL.Scheme
	r.Header.Set("X-Forwarded-Host", r.Header.Get("Host"))
	r.Host = server.URL.Host

	// Forward the request to the server
	log.Printf("Forwarding request to %s", server.URL.String())
	proxy.ServeHTTP(w, r)
}

func main() {
	// Define backend servers
	servers := []string{
		"http://192.168.1.5:8080",
		"http://192.168.1.7:8080",
	}

	// Create load balancer
	lb := NewLoadBalancer(servers)

	// Start the load balancer server
	fmt.Println("Rock Whisperer Load Balancer starting on :8000")
	log.Fatal(http.ListenAndServe(":8000", lb))
}
'''
    
    try:
        print(f"  Deploying to {name}...")
        
        # Install Go if not present
        conn.run('which go || (apt update && apt install -y golang)', hide=True)
        
        # Create app directory
        conn.run('mkdir -p /root/rock-whisperer', hide=True)
        
        # Upload Go load balancer code
        conn.run('cat > /root/rock-whisperer/load_balancer.go << "EOF"\n' + load_balancer_code + '\nEOF', hide=True)
        
        # Build the Go application
        conn.run('cd /root/rock-whisperer && go build -o load_balancer load_balancer.go', hide=True)
        
        # Create a simple systemd service file
        service_file = '''
[Unit]
Description=Rock Whisperer Load Balancer
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/root/rock-whisperer
ExecStart=/root/rock-whisperer/load_balancer
Restart=always

[Install]
WantedBy=multi-user.target
'''
        
        conn.run('cat > /etc/systemd/system/rock-whisperer-lb.service << "EOF"\n' + service_file + '\nEOF', hide=True)
        
        # Enable and start the service
        conn.run('systemctl daemon-reload', hide=True)
        conn.run('systemctl enable rock-whisperer-lb.service', hide=True)
        conn.run('systemctl restart rock-whisperer-lb.service', hide=True)
        
        print(f"  ✓ {name}: Load balancer deployed and started")
        print(f"  Load balancer accessible at: http://{DEVICES[name]['host']}:8000")
    except Exception as e:
        print(f"  ✗ {name}: Deployment failed - {e}")

@task
def deploy_telemetry_agent(c):
    """Deploy the simplified telemetry agent to all SBCs"""
    print("Deploying simplified telemetry agent to all SBCs...")
    connections = get_connections()
    
    # Read the telemetry agent code from file
    with open('telemetry_agent_simple.go', 'r') as f:
        telemetry_agent_code = f.read()
    
    for name, conn in connections.items():
        try:
            print(f"  Deploying to {name}...")
            
            # Install Go if not present
            conn.run('which go || (apt update && apt install -y golang)', hide=True)
            
            # Create app directory
            conn.run('mkdir -p /root/rock-whisperer-telemetry', hide=True)
            
            # Upload telemetry agent code
            conn.run('cat > /root/rock-whisperer-telemetry/main.go << "EOF"\n' + telemetry_agent_code + '\nEOF', hide=True)
            
            # Build the Go application
            conn.run('cd /root/rock-whisperer-telemetry && (go mod init telemetry-agent 2>/dev/null || echo "go.mod already exists") && go mod tidy && go build -o telemetry-agent main.go', hide=True)
            
            # Create a simple systemd service file
            service_file = f'''
[Unit]
Description=Rock Whisperer Telemetry Agent
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/root/rock-whisperer-telemetry
ExecStart=/root/rock-whisperer-telemetry/telemetry-agent
Restart=always
Environment=DEVICE_NAME={name}

[Install]
WantedBy=multi-user.target
'''
            
            conn.run('cat > /etc/systemd/system/rock-whisperer-telemetry.service << "EOF"\n' + service_file + '\nEOF', hide=True)
            
            # Enable and start the service
            conn.run('systemctl daemon-reload', hide=True)
            conn.run('systemctl enable rock-whisperer-telemetry.service', hide=True)
            conn.run('systemctl restart rock-whisperer-telemetry.service', hide=True)
            
            print(f"  ✓ {name}: Telemetry agent deployed and started")
        except Exception as e:
            print(f"  ✗ {name}: Deployment failed - {e}")

@task
def stop_services(c):
    """Stop services on all devices"""
    print("Stopping services on all devices...")
    connections = get_connections()
    
    for name, conn in connections.items():
        try:
            conn.run('systemctl stop rock-whisperer.service', hide=True)
            print(f"  {name}: Web server service stopped")
        except Exception as e:
            print(f"  {name}: Failed to stop service - {e}")

@task
def start_services(c):
    """Start services on all devices"""
    print("Starting services on all devices...")
    connections = get_connections()
    
    for name, conn in connections.items():
        try:
            conn.run('systemctl start rock-whisperer.service', hide=True)
            print(f"  {name}: Web server service started")
        except Exception as e:
            print(f"  {name}: Failed to start service - {e}")

@task
def restart_services(c):
    """Restart services on all devices"""
    print("Restarting services on all devices...")
    connections = get_connections()
    
    for name, conn in connections.items():
        try:
            conn.run('systemctl restart rock-whisperer.service', hide=True)
            print(f"  {name}: Web server service restarted")
        except Exception as e:
            print(f"  {name}: Failed to restart service - {e}")

@task
def scale_up(c):
    """Scale up by adding more services or resources"""
    print("Scaling up services...")
    # For now, we'll just restart with optimized settings
    restart_services(c)
    print("  Services restarted with updated configuration")

@task
def scale_down(c):
    """Scale down by reducing services or resources"""
    print("Scaling down services...")
    # For now, we'll just restart with optimized settings
    restart_services(c)
    print("  Services restarted with updated configuration")