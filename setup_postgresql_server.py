#!/usr/bin/env python3
"""
Setup script for configuring hbtx-2 as a dedicated PostgreSQL database server.
"""

from fabric import Connection
import time

# Device configuration
HBTX_2_CONFIG = {
    'host': '192.168.1.7',
    'user': 'root',
    'password': '1234'
}

def setup_postgresql_server():
    """Set up hbtx-2 as a dedicated PostgreSQL database server"""
    print("Setting up hbtx-2 as dedicated PostgreSQL database server...")
    
    # Create connection
    conn = Connection(
        host=HBTX_2_CONFIG['host'],
        user=HBTX_2_CONFIG['user'],
        connect_kwargs={'password': HBTX_2_CONFIG['password']}
    )
    
    try:
        print("  Connecting to hbtx-2...")
        
        # Update package list
        print("  Updating package list...")
        conn.run('apt update', hide=True)
        
        # Install PostgreSQL
        print("  Installing PostgreSQL...")
        conn.run('apt install -y postgresql postgresql-contrib', hide=True)
        
        # Start and enable PostgreSQL service
        print("  Starting PostgreSQL service...")
        conn.run('systemctl start postgresql', hide=True)
        conn.run('systemctl enable postgresql', hide=True)
        
        # Wait for service to start
        time.sleep(5)
        
        # Find PostgreSQL version
        print("  Finding PostgreSQL version...")
        result = conn.run('ls /etc/postgresql/', hide=True)
        pg_versions = result.stdout.strip().split()
        
        if len(pg_versions) > 0:
            pg_version = pg_versions[0]
            print(f"  Found PostgreSQL version: {pg_version}")
            
            # Configure PostgreSQL to allow remote connections
            print("  Configuring PostgreSQL for remote connections...")
            
            # Update postgresql.conf to listen on all addresses
            conn.run(f"sed -i \"s/#listen_addresses = 'localhost'/listen_addresses = '*'/\" /etc/postgresql/{pg_version}/main/postgresql.conf", hide=True)
            
            # Update pg_hba.conf to allow connections from hbtx-1
            conn.run(f"echo 'host all all 192.168.1.5/32 md5' >> /etc/postgresql/{pg_version}/main/pg_hba.conf", hide=True)
            
            # Restart PostgreSQL to apply configuration changes
            print("  Restarting PostgreSQL...")
            conn.run('systemctl restart postgresql', hide=True)
            
            # Wait for restart
            time.sleep(5)
            
            # Create database and user
            print("  Creating database and user...")
            conn.run("sudo -u postgres psql -c \"CREATE USER rockwhisperer WITH PASSWORD 'rockwhisperer123';\"", hide=True)
            conn.run("sudo -u postgres psql -c \"CREATE DATABASE rockwhisperer OWNER rockwhisperer;\"", hide=True)
            conn.run("sudo -u postgres psql -c \"GRANT ALL PRIVILEGES ON DATABASE rockwhisperer TO rockwhisperer;\"", hide=True)
            
            print("  ✓ hbtx-2 configured as PostgreSQL database server")
            print("    Database: rockwhisperer")
            print("    User: rockwhisperer")
            print("    Password: rockwhisperer123")
            print("    Access: 192.168.1.5 (hbtx-1) only")
            
        else:
            print("  ✗ Could not find PostgreSQL configuration directory")
            
    except Exception as e:
        print(f"  ✗ Failed to configure hbtx-2: {e}")

if __name__ == "__main__":
    setup_postgresql_server()
