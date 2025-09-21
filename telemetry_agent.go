package main

import (
	"context"
	"fmt"
	"log"
	"math/rand"
	"net/http"
	"os"
	"os/exec"
	"runtime"
	"strconv"
	"strings"
	"time"

	"github.com/prometheus/client_golang/prometheus"
	"github.com/prometheus/client_golang/prometheus/promauto"
	"github.com/prometheus/client_golang/prometheus/promhttp"
)

// SystemMetrics holds system metrics
type SystemMetrics struct {
	CPUUsage      prometheus.Gauge
	MemoryUsage   prometheus.Gauge
	DiskUsage     prometheus.Gauge
	NetworkRX     prometheus.Counter
	NetworkTX     prometheus.Counter
	Temperature   prometheus.Gauge
	Uptime        prometheus.Gauge
	LoadAverage   prometheus.Gauge
}

// TelemetryAgent represents our telemetry agent
type TelemetryAgent struct {
	metrics    *SystemMetrics
	deviceName string
}

// NewTelemetryAgent creates a new telemetry agent
func NewTelemetryAgent(deviceName string) *TelemetryAgent {
	// Create metrics
	cpuUsage := promauto.NewGauge(prometheus.GaugeOpts{
		Name: "rock_whisperer_cpu_usage_percent",
		Help: "CPU usage percentage",
	})

	memoryUsage := promauto.NewGauge(prometheus.GaugeOpts{
		Name: "rock_whisperer_memory_usage_percent",
		Help: "Memory usage percentage",
	})

	diskUsage := promauto.NewGauge(prometheus.GaugeOpts{
		Name: "rock_whisperer_disk_usage_percent",
		Help: "Disk usage percentage",
	})

	networkRX := promauto.NewCounter(prometheus.CounterOpts{
		Name: "rock_whisperer_network_rx_bytes_total",
		Help: "Total network bytes received",
	})

	networkTX := promauto.NewCounter(prometheus.CounterOpts{
		Name: "rock_whisperer_network_tx_bytes_total",
		Help: "Total network bytes transmitted",
	})

	temperature := promauto.NewGauge(prometheus.GaugeOpts{
		Name: "rock_whisperer_temperature_celsius",
		Help: "System temperature in Celsius",
	})

	uptime := promauto.NewGauge(prometheus.GaugeOpts{
		Name: "rock_whisperer_uptime_seconds",
		Help: "System uptime in seconds",
	})

	loadAverage := promauto.NewGauge(prometheus.GaugeOpts{
		Name: "rock_whisperer_load_average",
		Help: "System load average",
	})

	metrics := &SystemMetrics{
		CPUUsage:    cpuUsage,
		MemoryUsage: memoryUsage,
		DiskUsage:   diskUsage,
		NetworkRX:   networkRX,
		NetworkTX:   networkTX,
		Temperature: temperature,
		Uptime:      uptime,
		LoadAverage: loadAverage,
	}

	return &TelemetryAgent{
		metrics:    metrics,
		deviceName: deviceName,
	}
}

// getCPUUsage returns simulated CPU usage
func (ta *TelemetryAgent) getCPUUsage() float64 {
	// In a real implementation, you would read from /proc/stat or use a library
	// For simulation, we'll generate realistic values
	base := 20.0
	variation := 30.0
	return base + variation*rand.Float64()
}

// getMemoryUsage returns simulated memory usage
func (ta *TelemetryAgent) getMemoryUsage() float64 {
	// In a real implementation, you would read from /proc/meminfo
	// For simulation, we'll generate realistic values
	base := 40.0
	variation := 25.0
	return base + variation*rand.Float64()
}

// getDiskUsage returns disk usage percentage
func (ta *TelemetryAgent) getDiskUsage() float64 {
	// In a real implementation, you would use df command or syscall.Statfs
	// For simulation, we'll generate realistic values
	base := 30.0
	variation := 20.0
	return base + variation*rand.Float64()
}

// getNetworkStats returns simulated network stats
func (ta *TelemetryAgent) getNetworkStats() (rx, tx float64) {
	// In a real implementation, you would read from /proc/net/dev
	// For simulation, we'll generate increasing values
	rx = 1000000.0 + rand.Float64()*1000000.0
	tx = 800000.0 + rand.Float64()*800000.0
	return rx, tx
}

// getTemperature returns simulated temperature
func (ta *TelemetryAgent) getTemperature() float64 {
	// In a real implementation, you would read from thermal zones
	// For simulation, we'll generate realistic values
	base := 45.0
	variation := 15.0
	return base + variation*rand.Float64()
}

// getUptime returns system uptime
func (ta *TelemetryAgent) getUptime() float64 {
	// In a real implementation, you would read from /proc/uptime
	// For simulation, we'll generate increasing values
	return time.Now().Unix() - 100000 // Simulate 100k seconds uptime
}

// getLoadAverage returns system load average
func (ta *TelemetryAgent) getLoadAverage() float64 {
	// In a real implementation, you would read from /proc/loadavg
	// For simulation, we'll generate realistic values
	base := 0.5
	variation := 1.0
	return base + variation*rand.Float64()
}

// collectMetrics collects and updates all metrics
func (ta *TelemetryAgent) collectMetrics() {
	// Collect CPU usage
	cpu := ta.getCPUUsage()
	ta.metrics.CPUUsage.Set(cpu)

	// Collect memory usage
	mem := ta.getMemoryUsage()
	ta.metrics.MemoryUsage.Set(mem)

	// Collect disk usage
	disk := ta.getDiskUsage()
	ta.metrics.DiskUsage.Set(disk)

	// Collect network stats
	rx, tx := ta.getNetworkStats()
	// We're using counters, so we'll add to them
	ta.metrics.NetworkRX.Add(rx)
	ta.metrics.NetworkTX.Add(tx)

	// Collect temperature
	temp := ta.getTemperature()
	ta.metrics.Temperature.Set(temp)

	// Collect uptime
	uptime := ta.getUptime()
	ta.metrics.Uptime.Set(uptime)

	// Collect load average
	load := ta.getLoadAverage()
	ta.metrics.LoadAverage.Set(load)

	log.Printf("Collected metrics for %s - CPU: %.2f%%, Memory: %.2f%%, Disk: %.2f%%", 
		ta.deviceName, cpu, mem, disk)
}

// start begins the metrics collection
func (ta *TelemetryAgent) start() {
	// Start collecting metrics every 10 seconds
	ticker := time.NewTicker(10 * time.Second)
	defer ticker.Stop()

	// Collect initial metrics
	ta.collectMetrics()

	for range ticker.C {
		ta.collectMetrics()
	}
}

func main() {
	// Get device name
	deviceName, err := os.Hostname()
	if err != nil {
		deviceName = "unknown"
	}

	// Create telemetry agent
	agent := NewTelemetryAgent(deviceName)

	// Start metrics collection in a goroutine
	go agent.start()

	// Expose metrics on /metrics endpoint
	http.Handle("/metrics", promhttp.Handler())
	
	// Add a simple health check endpoint
	http.HandleFunc("/health", func(w http.ResponseWriter, r *http.Request) {
		fmt.Fprintf(w, "OK - %s telemetry agent running", deviceName)
	})

	log.Println("Rock Whisperer Telemetry Agent starting on :9100")
	log.Fatal(http.ListenAndServe(":9100", nil))
}