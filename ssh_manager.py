#!/usr/bin/env python3
"""
Rock Whisperer - SSH Connection Manager
Manages SSH connections to multiple SBCs for DevOps automation practice.
"""

import paramiko
import threading
import time
from typing import Dict, List, Optional
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SBCDevice:
    """Represents a single SBC device with SSH connectivity"""
    
    def __init__(self, name: str, ip: str, username: str, password: str):
        self.name = name
        self.ip = ip
        self.username = username
        self.password = password
        self.ssh_client: Optional[paramiko.SSHClient] = None
        self.is_connected = False
        
    def connect(self) -> bool:
        """Establish SSH connection to the device"""
        try:
            self.ssh_client = paramiko.SSHClient()
            self.ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            self.ssh_client.connect(
                hostname=self.ip,
                username=self.username,
                password=self.password,
                timeout=10
            )
            self.is_connected = True
            logger.info(f"Successfully connected to {self.name} ({self.ip})")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to {self.name} ({self.ip}): {str(e)}")
            self.is_connected = False
            return False
            
    def disconnect(self):
        """Close SSH connection to the device"""
        if self.ssh_client:
            self.ssh_client.close()
            self.is_connected = False
            logger.info(f"Disconnected from {self.name} ({self.ip})")
            
    def execute_command(self, command: str) -> tuple[int, str, str]:
        """Execute a command on the device and return (exit_code, stdout, stderr)"""
        if not self.is_connected or not self.ssh_client:
            logger.error(f"Not connected to {self.name}")
            return (1, "", "Not connected")
            
        try:
            stdin, stdout, stderr = self.ssh_client.exec_command(command)
            exit_status = stdout.channel.recv_exit_status()
            output = stdout.read().decode('utf-8')
            error = stderr.read().decode('utf-8')
            return (exit_status, output, error)
        except Exception as e:
            logger.error(f"Failed to execute command on {self.name}: {str(e)}")
            return (1, "", str(e))

class SSHManager:
    """Manages SSH connections to multiple SBC devices"""
    
    def __init__(self):
        self.devices: Dict[str, SBCDevice] = {}
        self.lock = threading.Lock()
        
    def add_device(self, name: str, ip: str, username: str, password: str):
        """Add a device to the manager"""
        device = SBCDevice(name, ip, username, password)
        self.devices[name] = device
        logger.info(f"Added device {name} ({ip}) to manager")
        
    def connect_all(self) -> Dict[str, bool]:
        """Connect to all devices and return connection status"""
        results = {}
        threads = []
        
        def connect_device(name, device):
            results[name] = device.connect()
            
        # Connect to all devices in parallel
        for name, device in self.devices.items():
            thread = threading.Thread(target=connect_device, args=(name, device))
            threads.append(thread)
            thread.start()
            
        # Wait for all connections to complete
        for thread in threads:
            thread.join()
            
        return results
        
    def disconnect_all(self):
        """Disconnect from all devices"""
        for device in self.devices.values():
            device.disconnect()
            
    def execute_on_device(self, device_name: str, command: str) -> tuple[int, str, str]:
        """Execute a command on a specific device"""
        if device_name not in self.devices:
            return (1, "", f"Device {device_name} not found")
            
        device = self.devices[device_name]
        return device.execute_command(command)
        
    def execute_on_all(self, command: str) -> Dict[str, tuple[int, str, str]]:
        """Execute a command on all devices and return results"""
        results = {}
        threads = []
        
        def execute_on_device(name, device):
            results[name] = device.execute_command(command)
            
        # Execute on all devices in parallel
        for name, device in self.devices.items():
            thread = threading.Thread(target=execute_on_device, args=(name, device))
            threads.append(thread)
            thread.start()
            
        # Wait for all executions to complete
        for thread in threads:
            thread.join()
            
        return results
        
    def get_device_status(self) -> Dict[str, bool]:
        """Get connection status of all devices"""
        return {name: device.is_connected for name, device in self.devices.items()}

# Example usage and initialization
if __name__ == "__main__":
    # Initialize the SSH manager
    ssh_manager = SSHManager()
    
    # Add our SBC devices
    ssh_manager.add_device("hbtx-1", "192.168.1.5", "root", "12345")
    ssh_manager.add_device("hbtx-2", "192.168.1.7", "root", "12345")
    
    # Connect to all devices
    print("Connecting to devices...")
    connection_results = ssh_manager.connect_all()
    
    for device, success in connection_results.items():
        if success:
            print(f"✓ Connected to {device}")
        else:
            print(f"✗ Failed to connect to {device}")
    
    # Test command execution
    print("\nTesting command execution...")
    results = ssh_manager.execute_on_all("uptime")
    
    for device, (exit_code, output, error) in results.items():
        if exit_code == 0:
            print(f"{device}: {output.strip()}")
        else:
            print(f"{device}: Error - {error}")
    
    # Clean up connections
    ssh_manager.disconnect_all()
    print("\nDisconnected from all devices")