#!/usr/bin/env python3
"""
Quick Load Balancer Stress Test
Tests the load balancer integrity under high load.
"""

import requests
import threading
import time
from collections import defaultdict, Counter
import statistics

def test_load_balancer_integrity():
    """Test if the load balancer is distributing requests properly under stress"""
    print("Testing Load Balancer Integrity Under Stress")
    print("=" * 50)
    
    # Configuration
    TARGET_URL = "http://192.168.1.5:8000"  # Load balancer URL
    NUM_REQUESTS = 10000  # 10k requests for quick test
    CONCURRENCY = 50  # Number of concurrent threads
    
    results = []
    errors = 0
    responses_by_server = defaultdict(int)
    response_times = []
    lock = threading.Lock()
    
    def make_request():
        """Make a single request and record the result"""
        nonlocal errors
        try:
            start_time = time.time()
            response = requests.get(TARGET_URL, timeout=10)
            end_time = time.time()
            
            response_time = (end_time - start_time) * 1000  # Convert to milliseconds
            
            with lock:
                if response.status_code == 200:
                    results.append(response_time)
                    response_times.append(response_time)
                    
                    # Extract server name from response
                    content = response.text
                    if "hbtx-1" in content:
                        responses_by_server["hbtx-1"] += 1
                    elif "hbtx-2" in content:
                        responses_by_server["hbtx-2"] += 1
                else:
                    errors += 1
                    
        except Exception as e:
            with lock:
                errors += 1
    
    def worker(num_requests_per_worker):
        """Worker thread that makes requests"""
        for _ in range(num_requests_per_worker):
            make_request()
    
    # Start test
    print(f"Sending {NUM_REQUESTS:,} requests with concurrency {CONCURRENCY}")
    start_time = time.time()
    
    # Create and start worker threads
    threads = []
    requests_per_worker = NUM_REQUESTS // CONCURRENCY
    
    for i in range(CONCURRENCY):
        # Distribute any remainder requests among the first few workers
        extra = 1 if i < (NUM_REQUESTS % CONCURRENCY) else 0
        worker_requests = requests_per_worker + extra
        
        thread = threading.Thread(target=worker, args=(worker_requests,))
        threads.append(thread)
        thread.start()
    
    # Wait for all threads to complete
    for thread in threads:
        thread.join()
    
    end_time = time.time()
    total_time = end_time - start_time
    
    # Print results
    total_requests = len(results) + errors
    successful_requests = len(results)
    success_rate = (successful_requests / total_requests) * 100 if total_requests > 0 else 0
    
    print(f"\nRESULTS:")
    print(f"  Total requests: {total_requests:,}")
    print(f"  Successful requests: {successful_requests:,}")
    print(f"  Failed requests: {errors:,}")
    print(f"  Success rate: {success_rate:.2f}%")
    print(f"  Total time: {total_time:.2f} seconds")
    print(f"  Requests per second: {total_requests/total_time:.2f}")
    
    if results:
        print(f"\n  Response Time Statistics:")
        print(f"    Average: {statistics.mean(results):.2f} ms")
        print(f"    Median: {statistics.median(results):.2f} ms")
        print(f"    95th percentile: {sorted(results)[int(0.95 * len(results))]:.2f} ms")
        print(f"    Min: {min(results):.2f} ms")
        print(f"    Max: {max(results):.2f} ms")
    
    print(f"\n  Load Distribution:")
    for server, count in responses_by_server.items():
        percentage = (count / successful_requests) * 100 if successful_requests > 0 else 0
        print(f"    {server}: {count:,} requests ({percentage:.2f}%)")
    
    # Check load balancing integrity
    print(f"\n  LOAD BALANCER INTEGRITY CHECK:")
    if len(responses_by_server) == 2:
        hbtx1_count = responses_by_server.get("hbtx-1", 0)
        hbtx2_count = responses_by_server.get("hbtx-2", 0)
        
        # Calculate the difference percentage
        total_successful = hbtx1_count + hbtx2_count
        if total_successful > 0:
            diff_percentage = abs(hbtx1_count - hbtx2_count) / total_successful * 100
            print(f"    Distribution difference: {diff_percentage:.2f}%")
            
            if diff_percentage < 10:
                print(f"    ✓ Load balancer is distributing requests evenly")
            else:
                print(f"    ⚠ Load balancer distribution is uneven")
        else:
            print(f"    ✗ No successful requests recorded")
    else:
        print(f"    ✗ Load balancer is not distributing to both servers")
    
    # Overall health check
    if success_rate >= 99.5:
        print(f"  ✓ Load balancer is healthy under stress")
    else:
        print(f"  ⚠ Load balancer may be experiencing issues under stress")
    
    return success_rate >= 95

if __name__ == "__main__":
    success = test_load_balancer_integrity()
    if success:
        print(f"\n🎉 Load balancer stress test PASSED")
    else:
        print(f"\n❌ Load balancer stress test FAILED")