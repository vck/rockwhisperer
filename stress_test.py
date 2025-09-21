#!/usr/bin/env python3
"""
Rock Whisperer Stress Testing Script
Tests the load balancer and SBC cluster under high load conditions.
"""

import requests
import threading
import time
from collections import defaultdict, deque
import statistics
import csv
from datetime import datetime

class StressTester:
    def __init__(self, target_url, num_requests=100000, concurrency=100, ramp_up_time=30):
        self.target_url = target_url
        self.num_requests = num_requests
        self.concurrency = concurrency
        self.ramp_up_time = ramp_up_time
        self.results = []
        self.errors = 0
        self.responses_by_server = defaultdict(int)
        self.response_times = deque(maxlen=100000)  # Keep all response times for analysis
        self.lock = threading.Lock()
        self.start_time = None
        self.end_time = None
        self.requests_per_second = []
        self.error_details = []
        
    def make_request(self, request_id):
        """Make a single request and record the result"""
        try:
            start_time = time.time()
            response = requests.get(self.target_url, timeout=30)
            end_time = time.time()
            
            response_time = (end_time - start_time) * 1000  # Convert to milliseconds
            
            with self.lock:
                if response.status_code == 200:
                    self.results.append((request_id, response.status_code, response_time, end_time))
                    self.response_times.append(response_time)
                    
                    # Extract server name from response
                    content = response.text
                    if "hbtx-1" in content:
                        self.responses_by_server["hbtx-1"] += 1
                    elif "hbtx-2" in content:
                        self.responses_by_server["hbtx-2"] += 1
                else:
                    self.errors += 1
                    self.error_details.append({
                        'request_id': request_id,
                        'status_code': response.status_code,
                        'error': f"HTTP {response.status_code}",
                        'timestamp': end_time
                    })
                    
        except Exception as e:
            with self.lock:
                self.errors += 1
                self.error_details.append({
                    'request_id': request_id,
                    'status_code': 0,
                    'error': str(e),
                    'timestamp': time.time()
                })
    
    def worker(self, num_requests_per_worker, worker_id):
        """Worker thread that makes requests"""
        for i in range(num_requests_per_worker):
            request_id = f"worker-{worker_id}-req-{i}"
            self.make_request(request_id)
            
            # Add small delay to prevent overwhelming the system initially
            if i < 10:
                time.sleep(0.01)
    
    def measure_rps(self):
        """Measure requests per second during the test"""
        while not self.test_complete:
            time.sleep(1)
            with self.lock:
                if self.results:
                    # Calculate RPS for the last second
                    current_time = time.time()
                    recent_requests = [r for r in self.results if r[3] > current_time - 1]
                    rps = len(recent_requests)
                    self.requests_per_second.append(rps)
    
    def run_test(self):
        """Run the stress test"""
        print(f"Starting stress test: {self.num_requests:,} requests with concurrency {self.concurrency}")
        print(f"Target URL: {self.target_url}")
        print(f"Ramp-up time: {self.ramp_up_time} seconds")
        print("-" * 60)
        
        self.start_time = time.time()
        self.test_complete = False
        
        # Start RPS measurement in a separate thread
        rps_thread = threading.Thread(target=self.measure_rps)
        rps_thread.daemon = True
        rps_thread.start()
        
        # Create and start worker threads
        threads = []
        requests_per_worker = self.num_requests // self.concurrency
        
        for i in range(self.concurrency):
            # Distribute any remainder requests among the first few workers
            extra = 1 if i < (self.num_requests % self.concurrency) else 0
            worker_requests = requests_per_worker + extra
            
            thread = threading.Thread(target=self.worker, args=(worker_requests, i))
            threads.append(thread)
            thread.start()
            
            # Ramp up - add delay between starting workers
            if self.ramp_up_time > 0 and i < self.concurrency - 1:
                time.sleep(self.ramp_up_time / self.concurrency)
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        self.test_complete = True
        self.end_time = time.time()
        
        # Print results
        self.print_results()
        self.save_detailed_results()
        
    def print_results(self):
        """Print test results"""
        total_time = self.end_time - self.start_time
        total_requests = len(self.results) + self.errors
        successful_requests = len(self.results)
        success_rate = (successful_requests / total_requests) * 100 if total_requests > 0 else 0
        
        print("\n" + "=" * 60)
        print("STRESS TEST RESULTS")
        print("=" * 60)
        print(f"Total requests: {total_requests:,}")
        print(f"Successful requests: {successful_requests:,}")
        print(f"Failed requests: {self.errors:,}")
        print(f"Success rate: {success_rate:.2f}%")
        print(f"Total time: {total_time:.2f} seconds")
        print(f"Average RPS: {total_requests/total_time:.2f} requests/second")
        
        if self.requests_per_second:
            max_rps = max(self.requests_per_second)
            avg_rps = statistics.mean(self.requests_per_second)
            print(f"Peak RPS: {max_rps:,}")
            print(f"Average RPS: {avg_rps:.2f}")
        
        if self.results:
            response_times = [rt for _, _, rt, _ in self.results]
            print(f"\nResponse Time Statistics:")
            print(f"  Average: {statistics.mean(response_times):.2f} ms")
            print(f"  Median: {statistics.median(response_times):.2f} ms")
            print(f"  95th percentile: {self.percentile(response_times, 95):.2f} ms")
            print(f"  99th percentile: {self.percentile(response_times, 99):.2f} ms")
            print(f"  Min: {min(response_times):.2f} ms")
            print(f"  Max: {max(response_times):.2f} ms")
        
        print(f"\nLoad Distribution:")
        for server, count in self.responses_by_server.items():
            percentage = (count / successful_requests) * 100 if successful_requests > 0 else 0
            print(f"  {server}: {count:,} requests ({percentage:.2f}%)")
            
        if self.error_details:
            print(f"\nError Summary:")
            error_types = defaultdict(int)
            for error in self.error_details:
                error_types[error['error']] += 1
            for error_type, count in error_types.items():
                print(f"  {error_type}: {count} occurrences")
    
    def percentile(self, data, percentile):
        """Calculate percentile of a list of numbers"""
        if not data:
            return 0
        sorted_data = sorted(data)
        index = (percentile / 100) * (len(sorted_data) - 1)
        if index.is_integer():
            return sorted_data[int(index)]
        else:
            lower = sorted_data[int(index)]
            upper = sorted_data[min(int(index) + 1, len(sorted_data) - 1)]
            return lower + (upper - lower) * (index - int(index))
    
    def save_detailed_results(self):
        """Save detailed results to CSV files"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save response times
        with open(f'stress_test_results_{timestamp}.csv', 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['request_id', 'status_code', 'response_time_ms', 'timestamp'])
            for result in self.results:
                writer.writerow(result)
        
        # Save error details
        if self.error_details:
            with open(f'stress_test_errors_{timestamp}.csv', 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=['request_id', 'status_code', 'error', 'timestamp'])
                writer.writeheader()
                writer.writerows(self.error_details)
        
        print(f"\nDetailed results saved to stress_test_results_{timestamp}.csv")
        if self.error_details:
            print(f"Error details saved to stress_test_errors_{timestamp}.csv")

def monitor_sbc_resources():
    """Monitor SBC resource usage during the test"""
    print("Monitoring SBC resource usage...")
    
    # Test connectivity to telemetry endpoints
    sbc_endpoints = [
        "http://192.168.1.5:9100/metrics/prometheus",
        "http://192.168.1.7:9100/metrics/prometheus"
    ]
    
    for endpoint in sbc_endpoints:
        try:
            response = requests.get(endpoint, timeout=5)
            if response.status_code == 200:
                print(f"✓ {endpoint} is accessible")
            else:
                print(f"✗ {endpoint} returned status {response.status_code}")
        except Exception as e:
            print(f"✗ {endpoint} is unreachable: {e}")

if __name__ == "__main__":
    # Configuration
    TARGET_URL = "http://192.168.1.5:8000"  # Load balancer URL
    NUM_REQUESTS = 100000  # 100k requests
    CONCURRENCY = 100  # Number of concurrent threads
    RAMP_UP_TIME = 30  # Seconds to ramp up traffic
    
    print("Rock Whisperer Stress Testing")
    print("=" * 40)
    
    # Monitor SBC resources before test
    monitor_sbc_resources()
    
    # Run the stress test
    tester = StressTester(TARGET_URL, NUM_REQUESTS, CONCURRENCY, RAMP_UP_TIME)
    tester.run_test()