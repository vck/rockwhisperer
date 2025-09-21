#!/usr/bin/env python3
"""
Rock Whisperer Heavy Lifter - Python Version
Performs heavy database operations on PostgreSQL.
"""

import psycopg2
import random
import time
import logging
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class HeavyLifter:
    def __init__(self, host, port, database, user, password):
        self.host = host
        self.port = port
        self.database = database
        self.user = user
        self.password = password
        self.conn = None
    
    def connect(self):
        """Establish connection to PostgreSQL database"""
        try:
            self.conn = psycopg2.connect(
                host=self.host,
                port=self.port,
                database=self.database,
                user=self.user,
                password=self.password
            )
            logger.info("Connected to PostgreSQL database")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            return False
    
    def initialize_database(self):
        """Create necessary tables"""
        try:
            with self.conn.cursor() as cursor:
                # Create tables
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS data_points (
                        id SERIAL PRIMARY KEY,
                        timestamp TIMESTAMP NOT NULL,
                        value DOUBLE PRECISION NOT NULL,
                        category VARCHAR(50) NOT NULL
                    )
                """)
                
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS processed_results (
                        id SERIAL PRIMARY KEY,
                        timestamp TIMESTAMP NOT NULL,
                        operation VARCHAR(100) NOT NULL,
                        result DOUBLE PRECISION NOT NULL,
                        duration INTERVAL NOT NULL
                    )
                """)
                
                # Create indexes
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_data_points_timestamp 
                    ON data_points(timestamp)
                """)
                
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_data_points_category 
                    ON data_points(category)
                """)
                
                self.conn.commit()
                logger.info("Database initialized successfully")
                return True
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            self.conn.rollback()
            return False
    
    def generate_test_data(self, count):
        """Generate test data for processing"""
        logger.info(f"Generating {count} test data points...")
        
        try:
            with self.conn.cursor() as cursor:
                # Generate and insert data points
                categories = ["A", "B", "C", "D", "E"]
                batch_size = 1000
                inserted = 0
                
                for i in range(0, count, batch_size):
                    batch_count = min(batch_size, count - i)
                    data = []
                    
                    for j in range(batch_count):
                        timestamp = datetime.now() - timedelta(hours=random.randint(0, 365*24))
                        value = random.uniform(0, 1000)
                        category = random.choice(categories)
                        data.append((timestamp, value, category))
                    
                    # Insert batch
                    cursor.executemany(
                        "INSERT INTO data_points (timestamp, value, category) VALUES (%s, %s, %s)",
                        data
                    )
                    
                    inserted += batch_count
                    if inserted % 10000 == 0:
                        logger.info(f"Generated {inserted} data points")
                
                self.conn.commit()
                logger.info(f"Successfully generated {inserted} data points")
                return True
        except Exception as e:
            logger.error(f"Failed to generate test data: {e}")
            self.conn.rollback()
            return False
    
    def perform_time_based_aggregation(self):
        """Perform time-based aggregation"""
        logger.info("Performing time-based aggregation...")
        start_time = time.time()
        
        try:
            with self.conn.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO processed_results (timestamp, operation, result, duration)
                    SELECT 
                        NOW() as timestamp,
                        'time_based_aggregation' as operation,
                        AVG(value) as result,
                        '0 seconds'::interval as duration
                    FROM data_points 
                    WHERE timestamp >= NOW() - INTERVAL '30 days'
                    GROUP BY DATE_TRUNC('hour', timestamp)
                """)
                
                self.conn.commit()
                duration = time.time() - start_time
                logger.info(f"Time-based aggregation completed in {duration:.2f} seconds")
                return True
        except Exception as e:
            logger.error(f"Failed to perform time-based aggregation: {e}")
            self.conn.rollback()
            return False
    
    def perform_complex_join(self):
        """Perform complex join operations"""
        logger.info("Performing complex join operations...")
        start_time = time.time()
        
        try:
            with self.conn.cursor() as cursor:
                cursor.execute("""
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
                """)
                
                self.conn.commit()
                duration = time.time() - start_time
                logger.info(f"Complex join operations completed in {duration:.2f} seconds")
                return True
        except Exception as e:
            logger.error(f"Failed to perform complex join operations: {e}")
            self.conn.rollback()
            return False
    
    def perform_statistical_analysis(self):
        """Perform statistical calculations"""
        logger.info("Performing statistical analysis...")
        start_time = time.time()
        
        try:
            with self.conn.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO processed_results (timestamp, operation, result, duration)
                    SELECT 
                        NOW() as timestamp,
                        'statistical_analysis' as operation,
                        STDDEV(value) as result,
                        '0 seconds'::interval as duration
                    FROM data_points
                    WHERE timestamp >= NOW() - INTERVAL '1 day'
                """)
                
                self.conn.commit()
                duration = time.time() - start_time
                logger.info(f"Statistical analysis completed in {duration:.2f} seconds")
                return True
        except Exception as e:
            logger.error(f"Failed to perform statistical analysis: {e}")
            self.conn.rollback()
            return False
    
    def process_data(self):
        """Perform all data processing operations"""
        logger.info("Starting heavy data processing...")
        
        operations = [
            self.perform_time_based_aggregation,
            self.perform_complex_join,
            self.perform_statistical_analysis
        ]
        
        for operation in operations:
            if not operation():
                return False
        
        logger.info("Heavy data processing completed successfully")
        return True
    
    def get_processing_stats(self):
        """Get statistics about processing"""
        try:
            with self.conn.cursor() as cursor:
                cursor.execute("""
                    SELECT 
                        operation,
                        COUNT(*) as count,
                        AVG(result) as avg_result
                    FROM processed_results
                    GROUP BY operation
                    ORDER BY count DESC
                """)
                
                results = cursor.fetchall()
                logger.info("Processing Statistics:")
                for operation, count, avg_result in results:
                    logger.info(f"  {operation}: {count} operations, avg result: {avg_result:.2f}")
                
                return True
        except Exception as e:
            logger.error(f"Failed to get processing stats: {e}")
            return False
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            logger.info("Database connection closed")

def main():
    """Main function"""
    logger.info("Rock Whisperer Heavy Lifter starting...")
    
    # Create heavy lifter
    hl = HeavyLifter(
        host="192.168.1.5",
        port=5432,
        database="rockwhisperer",
        user="rockwhisperer",
        password="rockwhisperer123"
    )
    
    # Connect to database
    if not hl.connect():
        logger.error("Failed to connect to database")
        return
    
    try:
        # Initialize database
        if not hl.initialize_database():
            logger.error("Failed to initialize database")
            return
        
        # Generate test data (100k records)
        if not hl.generate_test_data(100000):
            logger.error("Failed to generate test data")
            return
        
        # Process data
        if not hl.process_data():
            logger.error("Failed to process data")
            return
        
        # Show statistics
        hl.get_processing_stats()
        
        logger.info("Rock Whisperer Heavy Lifter completed successfully")
    finally:
        hl.close()

if __name__ == "__main__":
    main()