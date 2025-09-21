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