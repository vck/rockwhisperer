#!/usr/bin/env python3
"""
Rock Whisperer - Scaling and Load Balancing
Simple load balancing implementation for distributing requests between SBCs.
"""

import requests
import time
import random
from collections import deque

class LoadBalancer:
    \"\"\"Simple round-robin load balancer for Rock Whisperer SBCs\"\"\"
    
    def __init__(self, devices):
        self.devices = devices
        self.index = 0
        self.healthy_devices = set(devices.keys())
        self.request_count = 0
        self.response_times = deque(maxlen=100)  # Keep last 100 response times
        
    def health_check(self):
        \"\"\"Check health of all devices\"\"\"
        print("Performing health checks...")
        for name, url in self.devices.items():
            try:
                response = requests.get(f"{url}/", timeout=5)
                if response.status_code == 200:
                    self.healthy_devices.add(name)
                    print(f"  ✓ {name} is healthy")
                else:
                    self.healthy_devices.discard(name)
                    print(f"  ✗ {name} returned status {response.status_code}")
            except Exception as e:
                self.healthy_devices.discard(name)
                print(f"  ✗ {name} is unreachable: {e}")
                
    def get_next_device(self):
        \"\"\"Get next healthy device using round-robin\"\"\"
        if not self.healthy_devices:
            raise Exception("No healthy devices available")
            
        healthy_list = list(self.healthy_devices)
        device_name = healthy_list[self.index % len(healthy_list)]
        self.index = (self.index + 1) % len(healthy_list)
        return device_name, self.devices[device_name]
        
    def forward_request(self, path="/"):
        \"\"\"Forward a request to the next available device\"\"\"
        try:
            device_name, url = self.get_next_device()
            full_url = f"{url}{path}"
            
            start_time = time.time()
            response = requests.get(full_url, timeout=10)
            end_time = time.time()
            
            response_time = (end_time - start_time) * 1000  # Convert to milliseconds
            self.response_times.append(response_time)
            
            self.request_count += 1
            
            print(f"Request #{self.request_count} -> {device_name} ({full_url})")
            print(f"  Status: {response.status_code}")
            print(f"  Response time: {response_time:.2f}ms")
            print(f"  Response: {response.text.strip()}")
            
            return response
        except Exception as e:
            print(f"Error forwarding request: {e}")
            return None
            
    def get_stats(self):
        \"\"\"Get load balancer statistics\"\"\"
        if self.response_times:
            avg_response_time = sum(self.response_times) / len(self.response_times)
            min_response_time = min(self.response_times)
            max_response_time = max(self.response_times)
        else:
            avg_response_time = min_response_time = max_response_time = 0
            
        return {
            "total_requests": self.request_count,
            "healthy_devices": len(self.healthy_devices),
            "avg_response_time_ms": avg_response_time,
            "min_response_time_ms": min_response_time,
            "max_response_time_ms": max_response_time
        }

# Example usage
if __name__ == "__main__":
    # Define our SBC devices
    devices = {
        "hbtx-1": "http://192.168.1.5:8080",
        "hbtx-2": "http://192.168.1.7:8080"
    }
    
    # Create load balancer
    lb = LoadBalancer(devices)
    
    # Perform initial health check
    lb.health_check()
    
    # Simulate some requests
    print("\nSimulating requests...")
    for i in range(5):
        lb.forward_request("/")
        time.sleep(1)
        
    # Show statistics
    stats = lb.get_stats()
    print(f"\nLoad Balancer Statistics:")
    print(f"  Total requests: {stats['total_requests']}")
    print(f"  Healthy devices: {stats['healthy_devices']}")
    print(f"  Average response time: {stats['avg_response_time_ms']:.2f}ms")
