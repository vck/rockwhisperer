#!/usr/bin/env python3
"""
Rock Whisperer Load Testing Script
Simulates high traffic to test the load balancing and performance of our SBC cluster.
"""

import requests
import threading
import time
from collections import defaultdict, deque
import statistics

class LoadTester:
    def __init__(self, target_url, num_requests=100000, concurrency=50):
        self.target_url = target_url
        self.num_requests = num_requests
        self.concurrency = concurrency
        self.results = []
        self.errors = 0
        self.responses_by_server = defaultdict(int)
        self.response_times = deque(maxlen=10000)  # Keep last 10k response times
        self.lock = threading.Lock()
        
    def make_request(self):
        """Make a single request and record the result"""
        try:
            start_time = time.time()
            response = requests.get(self.target_url, timeout=10)
            end_time = time.time()
            
            response_time = (end_time - start_time) * 1000  # Convert to milliseconds
            
            with self.lock:
                if response.status_code == 200:
                    self.results.append((response.status_code, response_time))
                    self.response_times.append(response_time)
                    
                    # Extract server name from response
                    content = response.text
                    if "hbtx-1" in content:
                        self.responses_by_server["hbtx-1"] += 1
                    elif "hbtx-2" in content:
                        self.responses_by_server["hbtx-2"] += 1
                else:
                    self.errors += 1
                    
        except Exception as e:
            with self.lock:
                self.errors += 1
    
    def worker(self, num_requests_per_worker):
        """Worker thread that makes requests"""
        for _ in range(num_requests_per_worker):
            self.make_request()
    
    def run_test(self):
        """Run the load test"""
        print(f"Starting load test: {self.num_requests} requests with concurrency {self.concurrency}")
        print(f"Target URL: {self.target_url}")
        print("-" * 50)
        
        start_time = time.time()
        
        # Create and start worker threads
        threads = []
        requests_per_worker = self.num_requests // self.concurrency
        
        for i in range(self.concurrency):
            # Distribute any remainder requests among the first few workers
            extra = 1 if i < (self.num_requests % self.concurrency) else 0
            worker_requests = requests_per_worker + extra
            
            thread = threading.Thread(target=self.worker, args=(worker_requests,))
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        end_time = time.time()
        total_time = end_time - start_time
        
        # Print results
        self.print_results(total_time)
        
    def print_results(self, total_time):
        """Print test results"""
        total_requests = len(self.results) + self.errors
        successful_requests = len(self.results)
        success_rate = (successful_requests / total_requests) * 100 if total_requests > 0 else 0
        
        print("\n" + "=" * 50)
        print("LOAD TEST RESULTS")
        print("=" * 50)
        print(f"Total requests: {total_requests:,}")
        print(f"Successful requests: {successful_requests:,}")
        print(f"Failed requests: {self.errors:,}")
        print(f"Success rate: {success_rate:.2f}%")
        print(f"Total time: {total_time:.2f} seconds")
        print(f"Requests per second: {total_requests/total_time:.2f} RPS")
        
        if self.results:
            response_times = [rt for _, rt in self.results]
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
            
    def percentile(self, data, percentile):
        """Calculate percentile of a list of numbers"""
        size = len(data)
        if size == 0:
            return 0
        sorted_data = sorted(data)
        index = (percentile / 100) * (size - 1)
        if index.is_integer():
            return sorted_data[int(index)]
        else:
            lower = sorted_data[int(index)]
            upper = sorted_data[min(int(index) + 1, size - 1)]
            return lower + (upper - lower) * (index - int(index))

if __name__ == "__main__":
    # Configuration
    TARGET_URL = "http://192.168.1.5:8000"  # Load balancer URL
    NUM_REQUESTS = 100000  # 100k requests
    CONCURRENCY = 100  # Number of concurrent threads
    
    # Run the load test
    tester = LoadTester(TARGET_URL, NUM_REQUESTS, CONCURRENCY)
    tester.run_test()