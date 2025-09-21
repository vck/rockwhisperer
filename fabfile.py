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
def deploy_heavy_lifter(c):
    """Deploy the heavy lifter application to hbtx-1"""
    print("Deploying heavy lifter application to hbtx-1...")
    connections = get_connections()
    
    # We'll deploy the heavy lifter to the first device
    name = 'hbtx-1'
    conn = connections[name]
    
    heavy_lifter_code = '''
package main

import (
	"database/sql"
	"fmt"
	"log"
	"math/rand"
	"time"

	_ "github.com/lib/pq"
)

// Database configuration
const (
	host     = "192.168.1.5"
	port     = 5432
	user     = "rockwhisperer"
	password = "rockwhisperer123"
	dbname   = "rockwhisperer"
)

// DataPoint represents a data point for processing
type DataPoint struct {
	ID        int
	Timestamp time.Time
	Value     float64
	Category  string
}

// HeavyLifter handles complex data processing
type HeavyLifter struct {
	db *sql.DB
}

// NewHeavyLifter creates a new heavy lifter
func NewHeavyLifter() (*HeavyLifter, error) {
	// Connection string
	psqlInfo := fmt.Sprintf("host=%s port=%d user=%s "+
		"password=%s dbname=%s sslmode=disable",
		host, port, user, password, dbname)

	// Open database connection
	db, err := sql.Open("postgres", psqlInfo)
	if err != nil {
		return nil, err
	}

	// Test the connection
	err = db.Ping()
	if err != nil {
		return nil, err
	}

	return &HeavyLifter{db: db}, nil
}

// InitializeDatabase creates the necessary tables
func (hl *HeavyLifter) InitializeDatabase() error {
	// Create tables
	queries := []string{
		`CREATE TABLE IF NOT EXISTS data_points (
			id SERIAL PRIMARY KEY,
			timestamp TIMESTAMP NOT NULL,
			value DOUBLE PRECISION NOT NULL,
			category VARCHAR(50) NOT NULL
		)`,
		`CREATE TABLE IF NOT EXISTS processed_results (
			id SERIAL PRIMARY KEY,
			timestamp TIMESTAMP NOT NULL,
			operation VARCHAR(100) NOT NULL,
			result DOUBLE PRECISION NOT NULL,
			duration INTERVAL NOT NULL
		)`,
		`CREATE INDEX IF NOT EXISTS idx_data_points_timestamp ON data_points(timestamp)`,
		`CREATE INDEX IF NOT EXISTS idx_data_points_category ON data_points(category)`,
	}

	for _, query := range queries {
		_, err := hl.db.Exec(query)
		if err != nil {
			return fmt.Errorf("failed to create table: %v", err)
		}
	}

	log.Println("Database initialized successfully")
	return nil
}

// GenerateTestData creates test data for processing
func (hl *HeavyLifter) GenerateTestData(count int) error {
	log.Printf("Generating %d test data points...", count)

	// Prepare statement for inserting data
	stmt, err := hl.db.Prepare("INSERT INTO data_points(timestamp, value, category) VALUES($1, $2, $3)")
	if err != nil {
		return err
	}
	defer stmt.Close()

	// Generate and insert data points
	categories := []string{"A", "B", "C", "D", "E"}
	for i := 0; i < count; i++ {
		timestamp := time.Now().Add(-time.Duration(rand.Intn(365*24)) * time.Hour)
		value := rand.Float64() * 1000
		category := categories[rand.Intn(len(categories))]

		_, err := stmt.Exec(timestamp, value, category)
		if err != nil {
			return err
		}

		// Progress indicator
		if (i+1)%10000 == 0 {
			log.Printf("Generated %d data points", i+1)
		}
	}

	log.Printf("Successfully generated %d data points", count)
	return nil
}

// ProcessData performs complex data processing operations
func (hl *HeavyLifter) ProcessData() error {
	log.Println("Starting heavy data processing...")

	// Example 1: Complex aggregation with time-based grouping
	startTime := time.Now()
	err := hl.performTimeBasedAggregation()
	if err != nil {
		return err
	}
	duration := time.Since(startTime)
	hl.recordResult("time_based_aggregation", 0, duration)

	// Example 2: Complex joins and filtering
	startTime = time.Now()
	err = hl.performComplexJoin()
	if err != nil {
		return err
	}
	duration = time.Since(startTime)
	hl.recordResult("complex_join", 0, duration)

	// Example 3: Statistical calculations
	startTime = time.Now()
	err = hl.performStatisticalAnalysis()
	if err != nil {
		return err
	}
	duration = time.Since(startTime)
	hl.recordResult("statistical_analysis", 0, duration)

	log.Println("Heavy data processing completed")
	return nil
}

// performTimeBasedAggregation performs time-based aggregation
func (hl *HeavyLifter) performTimeBasedAggregation() error {
	query := `
		INSERT INTO processed_results (timestamp, operation, result, duration)
		SELECT 
			NOW() as timestamp,
			'time_based_aggregation' as operation,
			AVG(value) as result,
			'0 seconds'::interval as duration
		FROM data_points 
		WHERE timestamp >= NOW() - INTERVAL '30 days'
		GROUP BY DATE_TRUNC('hour', timestamp)
	`

	_, err := hl.db.Exec(query)
	return err
}

// performComplexJoin performs complex join operations
func (hl *HeavyLifter) performComplexJoin() error {
	query := `
		WITH ranked_data AS (
			SELECT 
				id,
				timestamp,
				value,
				category,
				ROW_NUMBER() OVER (PARTITION BY category ORDER BY value DESC) as rank
			FROM data_points
			WHERE timestamp >= NOW() - INTERVAL '7 days'
		)
		INSERT INTO processed_results (timestamp, operation, result, duration)
		SELECT 
			NOW() as timestamp,
			'complex_join' as operation,
			COUNT(*) as result,
			'0 seconds'::interval as duration
		FROM ranked_data
		WHERE rank <= 10
	`

	_, err := hl.db.Exec(query)
	return err
}

// performStatisticalAnalysis performs statistical calculations
func (hl *HeavyLifter) performStatisticalAnalysis() error {
	query := `
		INSERT INTO processed_results (timestamp, operation, result, duration)
		SELECT 
			NOW() as timestamp,
			'statistical_analysis' as operation,
			STDDEV(value) as result,
			'0 seconds'::interval as duration
		FROM data_points
		WHERE timestamp >= NOW() - INTERVAL '1 day'
	`

	_, err := hl.db.Exec(query)
	return err
}

// recordResult records the result of an operation
func (hl *HeavyLifter) recordResult(operation string, result float64, duration time.Duration) error {
	query := `
		INSERT INTO processed_results (timestamp, operation, result, duration)
		VALUES (NOW(), $1, $2, $3)
	`

	_, err := hl.db.Exec(query, operation, result, duration.String)
	return err
}

// GetProcessingStats returns statistics about processing
func (hl *HeavyLifter) GetProcessingStats() error {
	query := `
		SELECT 
			operation,
			COUNT(*) as count,
			AVG(result) as avg_result,
			MAX(duration::text::interval) as max_duration
		FROM processed_results
		GROUP BY operation
		ORDER BY count DESC
	`

	rows, err := hl.db.Query(query)
	if err != nil {
		return err
	}
	defer rows.Close()

	log.Println("Processing Statistics:")
	for rows.Next() {
		var operation string
		var count int
		var avgResult sql.NullFloat64
		var maxDuration sql.NullString

		err := rows.Scan(&operation, &count, &avgResult, &maxDuration)
		if err != nil {
			return err
		}

		log.Printf("  %s: %d operations, avg result: %.2f, max duration: %s",
			operation, count, avgResult.Float64, maxDuration.String)
	}

	return rows.Err()
}

// Close closes the database connection
func (hl *HeavyLifter) Close() {
	if hl.db != nil {
		hl.db.Close()
	}
}

func main() {
	log.Println("Rock Whisperer Heavy Lifter starting...")

	// Create heavy lifter
	hl, err := NewHeavyLifter()
	if err != nil {
		log.Fatalf("Failed to create heavy lifter: %v", err)
	}
	defer hl.Close()

	// Initialize database
	err = hl.InitializeDatabase()
	if err != nil {
		log.Fatalf("Failed to initialize database: %v", err)
	}

	// Generate test data (100k records)
	err = hl.GenerateTestData(100000)
	if err != nil {
		log.Fatalf("Failed to generate test data: %v", err)
	}

	// Process data
	err = hl.ProcessData()
	if err != nil {
		log.Fatalf("Failed to process data: %v", err)
	}

	// Show statistics
	err = hl.GetProcessingStats()
	if err != nil {
		log.Printf("Failed to get processing stats: %v", err)
	}

	log.Println("Rock Whisperer Heavy Lifter completed successfully")
}
'''
    
    try:
        print(f"  Deploying to {name}...")
        
        # Install Go if not present
        conn.run('which go || (apt update && apt install -y golang)', hide=True)
        
        # Install PostgreSQL development libraries
        conn.run('apt install -y libpq-dev', hide=True)
        
        # Install Go PostgreSQL driver
        conn.run('go install github.com/lib/pq@latest', hide=True)
        
        # Create app directory
        conn.run('mkdir -p /root/rock-whisperer-heavy-lifter', hide=True)
        
        # Upload heavy lifter code
        conn.run('cat > /root/rock-whisperer-heavy-lifter/main.go << "EOF"\\n' + heavy_lifter_code + '\\nEOF', hide=True)
        
        # Build the Go application
        conn.run('cd /root/rock-whisperer-heavy-lifter && go mod init heavy-lifter && go mod tidy && go build -o heavy-lifter main.go', hide=True)
        
        # Create a simple systemd service file
        service_file = '''
[Unit]
Description=Rock Whisperer Heavy Lifter
After=network.target postgresql.service

[Service]
Type=simple
User=root
WorkingDirectory=/root/rock-whisperer-heavy-lifter
ExecStart=/root/rock-whisperer-heavy-lifter/heavy-lifter
Restart=always

[Install]
WantedBy=multi-user.target
'''
        
        conn.run('cat > /etc/systemd/system/rock-whisperer-heavy-lifter.service << "EOF"\\n' + service_file + '\\nEOF', hide=True)
        
        # Enable and start the service
        conn.run('systemctl daemon-reload', hide=True)
        conn.run('systemctl enable rock-whisperer-heavy-lifter.service', hide=True)
        conn.run('systemctl restart rock-whisperer-heavy-lifter.service', hide=True)
        
        print(f"  ✓ {name}: Heavy lifter deployed and started")
    except Exception as e:
        print(f"  ✗ {name}: Deployment failed - {e}")

@task
def deploy_postgresql(c):
    """Deploy PostgreSQL database to all SBCs"""
    print("Deploying PostgreSQL database to all SBCs...")
    connections = get_connections()
    
    for name, conn in connections.items():
        try:
            print(f"  Deploying to {name}...")
            
            # Install PostgreSQL
            conn.run('which psql || (apt update && apt install -y postgresql postgresql-contrib)', hide=True)
            
            # Start and enable PostgreSQL service
            conn.run('systemctl start postgresql', hide=True)
            conn.run('systemctl enable postgresql', hide=True)
            
            # Wait a moment for the service to start
            time.sleep(5)
            
            # Create a database and user for our application
            conn.run('sudo -u postgres psql -c "CREATE USER rockwhisperer WITH PASSWORD \'rockwhisperer123\';"', hide=True)
            conn.run('sudo -u postgres psql -c "CREATE DATABASE rockwhisperer OWNER rockwhisperer;"', hide=True)
            conn.run('sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE rockwhisperer TO rockwhisperer;"', hide=True)
            
            print(f"  ✓ {name}: PostgreSQL deployed and configured")
            print(f"    Database: rockwhisperer")
            print(f"    User: rockwhisperer")
            print(f"    Password: rockwhisperer123")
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