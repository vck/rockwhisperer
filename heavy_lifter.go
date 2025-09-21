package main

import (
	"database/sql"
	"fmt"
	"log"
	"math/rand"
	"time"

	_ "github.com/lib/pq"
)

// Database configuration
const (
	host     = "192.168.1.5"
	port     = 5432
	user     = "rockwhisperer"
	password = "rockwhisperer123"
	dbname   = "rockwhisperer"
)

// DataPoint represents a data point for processing
type DataPoint struct {
	ID        int
	Timestamp time.Time
	Value     float64
	Category  string
}

// HeavyLifter handles complex data processing
type HeavyLifter struct {
	db *sql.DB
}

// NewHeavyLifter creates a new heavy lifter
func NewHeavyLifter() (*HeavyLifter, error) {
	// Connection string
	psqlInfo := fmt.Sprintf("host=%s port=%d user=%s "+
		"password=%s dbname=%s sslmode=disable",
		host, port, user, password, dbname)

	// Open database connection
	db, err := sql.Open("postgres", psqlInfo)
	if err != nil {
		return nil, err
	}

	// Test the connection
	err = db.Ping()
	if err != nil {
		return nil, err
	}

	return &HeavyLifter{db: db}, nil
}

// InitializeDatabase creates the necessary tables
func (hl *HeavyLifter) InitializeDatabase() error {
	// Create tables
	queries := []string{
		`CREATE TABLE IF NOT EXISTS data_points (
			id SERIAL PRIMARY KEY,
			timestamp TIMESTAMP NOT NULL,
			value DOUBLE PRECISION NOT NULL,
			category VARCHAR(50) NOT NULL
		)`,
		`CREATE TABLE IF NOT EXISTS processed_results (
			id SERIAL PRIMARY KEY,
			timestamp TIMESTAMP NOT NULL,
			operation VARCHAR(100) NOT NULL,
			result DOUBLE PRECISION NOT NULL,
			duration INTERVAL NOT NULL
		)`,
		`CREATE INDEX IF NOT EXISTS idx_data_points_timestamp ON data_points(timestamp)`,
		`CREATE INDEX IF NOT EXISTS idx_data_points_category ON data_points(category)`,
	}

	for _, query := range queries {
		_, err := hl.db.Exec(query)
		if err != nil {
			return fmt.Errorf("failed to create table: %v", err)
		}
	}

	log.Println("Database initialized successfully")
	return nil
}

// GenerateTestData creates test data for processing
func (hl *HeavyLifter) GenerateTestData(count int) error {
	log.Printf("Generating %d test data points...", count)

	// Prepare statement for inserting data
	stmt, err := hl.db.Prepare("INSERT INTO data_points(timestamp, value, category) VALUES($1, $2, $3)")
	if err != nil {
		return err
	}
	defer stmt.Close()

	// Generate and insert data points
	categories := []string{"A", "B", "C", "D", "E"}
	for i := 0; i < count; i++ {
		timestamp := time.Now().Add(-time.Duration(rand.Intn(365*24)) * time.Hour)
		value := rand.Float64() * 1000
		category := categories[rand.Intn(len(categories))]

		_, err := stmt.Exec(timestamp, value, category)
		if err != nil {
			return err
		}

		// Progress indicator
		if (i+1)%10000 == 0 {
			log.Printf("Generated %d data points", i+1)
		}
	}

	log.Printf("Successfully generated %d data points", count)
	return nil
}

// ProcessData performs complex data processing operations
func (hl *HeavyLifter) ProcessData() error {
	log.Println("Starting heavy data processing...")

	// Example 1: Complex aggregation with time-based grouping
	startTime := time.Now()
	err := hl.performTimeBasedAggregation()
	if err != nil {
		return err
	}
	duration := time.Since(startTime)
	hl.recordResult("time_based_aggregation", 0, duration)

	// Example 2: Complex joins and filtering
	startTime = time.Now()
	err = hl.performComplexJoin()
	if err != nil {
		return err
	}
	duration = time.Since(startTime)
	hl.recordResult("complex_join", 0, duration)

	// Example 3: Statistical calculations
	startTime = time.Now()
	err = hl.performStatisticalAnalysis()
	if err != nil {
		return err
	}
	duration = time.Since(startTime)
	hl.recordResult("statistical_analysis", 0, duration)

	log.Println("Heavy data processing completed")
	return nil
}

// performTimeBasedAggregation performs time-based aggregation
func (hl *HeavyLifter) performTimeBasedAggregation() error {
	query := `
		INSERT INTO processed_results (timestamp, operation, result, duration)
		SELECT 
			NOW() as timestamp,
			'time_based_aggregation' as operation,
			AVG(value) as result,
			'0 seconds'::interval as duration
		FROM data_points 
		WHERE timestamp >= NOW() - INTERVAL '30 days'
		GROUP BY DATE_TRUNC('hour', timestamp)
	`

	_, err := hl.db.Exec(query)
	return err
}

// performComplexJoin performs complex join operations
func (hl *HeavyLifter) performComplexJoin() error {
	query := `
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
	`

	_, err := hl.db.Exec(query)
	return err
}

// performStatisticalAnalysis performs statistical calculations
func (hl *HeavyLifter) performStatisticalAnalysis() error {
	query := `
		INSERT INTO processed_results (timestamp, operation, result, duration)
		SELECT 
			NOW() as timestamp,
			'statistical_analysis' as operation,
			STDDEV(value) as result,
			'0 seconds'::interval as duration
		FROM data_points
		WHERE timestamp >= NOW() - INTERVAL '1 day'
	`

	_, err := hl.db.Exec(query)
	return err
}

// recordResult records the result of an operation
func (hl *HeavyLifter) recordResult(operation string, result float64, duration time.Duration) error {
	query := `
		INSERT INTO processed_results (timestamp, operation, result, duration)
		VALUES (NOW(), $1, $2, $3)
	`

	_, err := hl.db.Exec(query, operation, result, duration.String())
	return err
}

// GetProcessingStats returns statistics about processing
func (hl *HeavyLifter) GetProcessingStats() error {
	query := `
		SELECT 
			operation,
			COUNT(*) as count,
			AVG(result) as avg_result,
			MAX(duration::text::interval) as max_duration
		FROM processed_results
		GROUP BY operation
		ORDER BY count DESC
	`

	rows, err := hl.db.Query(query)
	if err != nil {
		return err
	}
	defer rows.Close()

	log.Println("Processing Statistics:")
	for rows.Next() {
		var operation string
		var count int
		var avgResult sql.NullFloat64
		var maxDuration sql.NullString

		err := rows.Scan(&operation, &count, &avgResult, &maxDuration)
		if err != nil {
			return err
		}

		log.Printf("  %s: %d operations, avg result: %.2f, max duration: %s",
			operation, count, avgResult.Float64, maxDuration.String)
	}

	return rows.Err()
}

// Close closes the database connection
func (hl *HeavyLifter) Close() {
	if hl.db != nil {
		hl.db.Close()
	}
}

func main() {
	log.Println("Rock Whisperer Heavy Lifter starting...")

	// Create heavy lifter
	hl, err := NewHeavyLifter()
	if err != nil {
		log.Fatalf("Failed to create heavy lifter: %v", err)
	}
	defer hl.Close()

	// Initialize database
	err = hl.InitializeDatabase()
	if err != nil {
		log.Fatalf("Failed to initialize database: %v", err)
	}

	// Generate test data (100k records)
	err = hl.GenerateTestData(100000)
	if err != nil {
		log.Fatalf("Failed to generate test data: %v", err)
	}

	// Process data
	err = hl.ProcessData()
	if err != nil {
		log.Fatalf("Failed to process data: %v", err)
	}

	// Show statistics
	err = hl.GetProcessingStats()
	if err != nil {
		log.Printf("Failed to get processing stats: %v", err)
	}

	log.Println("Rock Whisperer Heavy Lifter completed successfully")
}