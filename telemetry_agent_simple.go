package main

import (
	"encoding/json"
	"fmt"
	"log"
	"math/rand"
	"net/http"
	"os"
	"time"
)

// Metrics represents system metrics
type Metrics struct {
	DeviceName    string  `json:"device_name"`
	Timestamp     int64   `json:"timestamp"`
	CPUUsage      float64 `json:"cpu_usage"`
	MemoryUsage   float64 `json:"memory_usage"`
	DiskUsage     float64 `json:"disk_usage"`
	NetworkRX     float64 `json:"network_rx_bytes"`
	NetworkTX     float64 `json:"network_tx_bytes"`
	Temperature   float64 `json:"temperature_celsius"`
	Uptime        float64 `json:"uptime_seconds"`
	LoadAverage   float64 `json:"load_average"`
}

// TelemetryServer handles metrics collection and serving
type TelemetryServer struct {
	deviceName string
	metrics    Metrics
}

// NewTelemetryServer creates a new telemetry server
func NewTelemetryServer(deviceName string) *TelemetryServer {
	return &TelemetryServer{
		deviceName: deviceName,
		metrics: Metrics{
			DeviceName: deviceName,
			Timestamp:  time.Now().Unix(),
		},
	}
}

// collectMetrics simulates collecting system metrics
func (ts *TelemetryServer) collectMetrics() {
	ts.metrics.Timestamp = time.Now().Unix()
	
	// Simulate realistic metrics
	ts.metrics.CPUUsage = 20.0 + rand.Float64()*30.0
	ts.metrics.MemoryUsage = 40.0 + rand.Float64()*25.0
	ts.metrics.DiskUsage = 30.0 + rand.Float64()*20.0
	ts.metrics.NetworkRX = 1000000.0 + rand.Float64()*1000000.0
	ts.metrics.NetworkTX = 800000.0 + rand.Float64()*800000.0
	ts.metrics.Temperature = 45.0 + rand.Float64()*15.0
	ts.metrics.Uptime = float64(time.Now().Unix() - 100000) // Simulate 100k seconds uptime
	ts.metrics.LoadAverage = 0.5 + rand.Float64()*1.0
	
	log.Printf("Collected metrics for %s - CPU: %.2f%%, Memory: %.2f%%, Disk: %.2f%%", 
		ts.deviceName, ts.metrics.CPUUsage, ts.metrics.MemoryUsage, ts.metrics.DiskUsage)
}

// metricsHandler serves metrics in JSON format
func (ts *TelemetryServer) metricsHandler(w http.ResponseWriter, r *http.Request) {
	ts.collectMetrics()
	
	w.Header().Set("Content-Type", "application/json")
	json.NewEncoder(w).Encode(ts.metrics)
}

// prometheusMetricsHandler serves metrics in Prometheus format
func (ts *TelemetryServer) prometheusMetricsHandler(w http.ResponseWriter, r *http.Request) {
	ts.collectMetrics()
	
	w.Header().Set("Content-Type", "text/plain; version=0.0.4")
	
	fmt.Fprintf(w, "# HELP rock_whisperer_cpu_usage_percent CPU usage percentage\n")
	fmt.Fprintf(w, "# TYPE rock_whisperer_cpu_usage_percent gauge\n")
	fmt.Fprintf(w, "rock_whisperer_cpu_usage_percent{device=\"%s\"} %.2f\n", ts.deviceName, ts.metrics.CPUUsage)
	
	fmt.Fprintf(w, "# HELP rock_whisperer_memory_usage_percent Memory usage percentage\n")
	fmt.Fprintf(w, "# TYPE rock_whisperer_memory_usage_percent gauge\n")
	fmt.Fprintf(w, "rock_whisperer_memory_usage_percent{device=\"%s\"} %.2f\n", ts.deviceName, ts.metrics.MemoryUsage)
	
	fmt.Fprintf(w, "# HELP rock_whisperer_disk_usage_percent Disk usage percentage\n")
	fmt.Fprintf(w, "# TYPE rock_whisperer_disk_usage_percent gauge\n")
	fmt.Fprintf(w, "rock_whisperer_disk_usage_percent{device=\"%s\"} %.2f\n", ts.deviceName, ts.metrics.DiskUsage)
	
	fmt.Fprintf(w, "# HELP rock_whisperer_network_rx_bytes_total Total network bytes received\n")
	fmt.Fprintf(w, "# TYPE rock_whisperer_network_rx_bytes_total counter\n")
	fmt.Fprintf(w, "rock_whisperer_network_rx_bytes_total{device=\"%s\"} %.2f\n", ts.deviceName, ts.metrics.NetworkRX)
	
	fmt.Fprintf(w, "# HELP rock_whisperer_network_tx_bytes_total Total network bytes transmitted\n")
	fmt.Fprintf(w, "# TYPE rock_whisperer_network_tx_bytes_total counter\n")
	fmt.Fprintf(w, "rock_whisperer_network_tx_bytes_total{device=\"%s\"} %.2f\n", ts.deviceName, ts.metrics.NetworkTX)
	
	fmt.Fprintf(w, "# HELP rock_whisperer_temperature_celsius System temperature in Celsius\n")
	fmt.Fprintf(w, "# TYPE rock_whisperer_temperature_celsius gauge\n")
	fmt.Fprintf(w, "rock_whisperer_temperature_celsius{device=\"%s\"} %.2f\n", ts.deviceName, ts.metrics.Temperature)
	
	fmt.Fprintf(w, "# HELP rock_whisperer_uptime_seconds System uptime in seconds\n")
	fmt.Fprintf(w, "# TYPE rock_whisperer_uptime_seconds gauge\n")
	fmt.Fprintf(w, "rock_whisperer_uptime_seconds{device=\"%s\"} %.2f\n", ts.deviceName, ts.metrics.Uptime)
	
	fmt.Fprintf(w, "# HELP rock_whisperer_load_average System load average\n")
	fmt.Fprintf(w, "# TYPE rock_whisperer_load_average gauge\n")
	fmt.Fprintf(w, "rock_whisperer_load_average{device=\"%s\"} %.2f\n", ts.deviceName, ts.metrics.LoadAverage)
}

// healthHandler provides a simple health check endpoint
func (ts *TelemetryServer) healthHandler(w http.ResponseWriter, r *http.Request) {
	fmt.Fprintf(w, "OK - %s telemetry agent running", ts.deviceName)
}

func main() {
	// Get device name
	deviceName, err := os.Hostname()
	if err != nil {
		deviceName = "unknown"
	}

	// Create telemetry server
	server := NewTelemetryServer(deviceName)

	// Set up HTTP routes
	http.HandleFunc("/metrics", server.metricsHandler)
	http.HandleFunc("/metrics/prometheus", server.prometheusMetricsHandler)
	http.HandleFunc("/health", server.healthHandler)

	log.Printf("Rock Whisperer Telemetry Agent starting on :9100 for device %s", deviceName)
	log.Fatal(http.ListenAndServe(":9100", nil))
}