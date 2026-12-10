package telemetry

import (
	"bufio"
	"fmt"
	"os"
	"runtime"
	"strconv"
	"strings"
	"sync"
	"time"
)

const SchemaVersion = "1.0.0"

type Observation struct {
	IdempotencyKey  string         `json:"idempotency_key"`
	MetricName      string         `json:"metric_name"`
	Value           *float64       `json:"value"`
	Unit            string         `json:"unit"`
	EventTimestamp  string         `json:"event_timestamp"`
	Source          string         `json:"source"`
	TargetComponent string         `json:"target_component,omitempty"`
	Window          string         `json:"window"`
	CollectionMethod string        `json:"collection_method"`
	QualityStatus   string         `json:"quality_status"`
	QualityNotes    string         `json:"quality_notes,omitempty"`
	Attributes      map[string]any `json:"attributes,omitempty"`
	SchemaVersion   string         `json:"schema_version"`
}

type StructuredLog struct {
	Timestamp string         `json:"timestamp"`
	Severity  string         `json:"severity"`
	Component string         `json:"component"`
	EventType string         `json:"event_type"`
	Message   string         `json:"message"`
}

// readAvailableMemoryMB reads MemAvailable from /proc/meminfo on Linux; returns nil if unavailable.
func readAvailableMemoryMB() *float64 {
	f, err := os.Open("/proc/meminfo")
	if err != nil {
		return nil
	}
	defer f.Close()
	scanner := bufio.NewScanner(f)
	for scanner.Scan() {
		line := scanner.Text()
		if strings.HasPrefix(line, "MemAvailable:") {
			fields := strings.Fields(line)
			if len(fields) >= 2 {
				if kb, convErr := strconv.ParseFloat(fields[1], 64); convErr == nil {
					mb := kb / 1024.0
					return &mb
				}
			}
		}
	}
	return nil
}

// CollectRunnerExecutionObservations captures genuine runner measurements and explicitly marks unavailable sources.
func CollectRunnerExecutionObservations(runKey, testID, runnerID string, durationMs int64, status string, completedAt time.Time) []Observation {
	ts := completedAt.UTC().Format(time.RFC3339Nano)
	dur := float64(durationMs)
	if dur < 0 {
		dur = 0
	}

	var memStats runtime.MemStats
	runtime.ReadMemStats(&memStats)
	runnerMemMB := float64(memStats.Alloc) / (1024.0 * 1024.0)

	attrs := map[string]any{
		"collector.id": "go_cli_execution_collector",
		"runner.id":    runnerID,
		"runner.os":    runtime.GOOS,
		"runner.arch":  runtime.GOARCH,
		"component":    testID,
	}

	obs := []Observation{
		{
			IdempotencyKey:   fmt.Sprintf("%s:exec_duration", runKey),
			MetricName:       "execution_duration_ms",
			Value:            &dur,
			Unit:             "ms",
			EventTimestamp:   ts,
			Source:           "runner_host",
			TargetComponent:  testID,
			Window:           "execution",
			CollectionMethod: "go_cli_execution_collector",
			QualityStatus:    "MEASURED",
			Attributes:       attrs,
			SchemaVersion:    SchemaVersion,
		},
		{
			IdempotencyKey:   fmt.Sprintf("%s:runner_mem", runKey),
			MetricName:       "runner_memory_mb",
			Value:            &runnerMemMB,
			Unit:             "mb",
			EventTimestamp:   ts,
			Source:           "runner_host",
			TargetComponent:  runnerID,
			Window:           "execution",
			CollectionMethod: "go_cli_execution_collector",
			QualityStatus:    "MEASURED",
			Attributes:       attrs,
			SchemaVersion:    SchemaVersion,
		},
	}

	availMB := readAvailableMemoryMB()
	if availMB != nil {
		obs = append(obs, Observation{
			IdempotencyKey:   fmt.Sprintf("%s:runner_avail_mem", runKey),
			MetricName:       "runner_available_memory_mb",
			Value:            availMB,
			Unit:             "mb",
			EventTimestamp:   ts,
			Source:           "runner_host",
			TargetComponent:  runnerID,
			Window:           "execution",
			CollectionMethod: "go_cli_execution_collector",
			QualityStatus:    "MEASURED",
			Attributes:       attrs,
			SchemaVersion:    SchemaVersion,
		})
	} else {
		obs = append(obs, Observation{
			IdempotencyKey:   fmt.Sprintf("%s:runner_avail_mem", runKey),
			MetricName:       "runner_available_memory_mb",
			Value:            nil,
			Unit:             "mb",
			EventTimestamp:   ts,
			Source:           "runner_host",
			TargetComponent:  runnerID,
			Window:           "execution",
			CollectionMethod: "go_cli_execution_collector",
			QualityStatus:    "UNAVAILABLE",
			QualityNotes:     "/proc/meminfo unavailable on this platform.",
			Attributes:       attrs,
			SchemaVersion:    SchemaVersion,
		})
	}

	// Explicitly mark uninstrumented target metrics as UNAVAILABLE (never fabricated as 0)
	obs = append(obs, Observation{
		IdempotencyKey:   fmt.Sprintf("%s:target_cpu_unavail", runKey),
		MetricName:       "target_cpu_percent",
		Value:            nil,
		Unit:             "percent",
		EventTimestamp:   ts,
		Source:           "target_app",
		TargetComponent:  testID,
		Window:           "execution",
		CollectionMethod: "go_cli_execution_collector",
		QualityStatus:    "UNAVAILABLE",
		QualityNotes:     "No target application resource collector attached during pytest run.",
		Attributes:       attrs,
		SchemaVersion:    SchemaVersion,
	})

	_ = status
	return obs
}

// BoundedBuffer stores telemetry batches up to MaxItems during transient network outages.
type BoundedBuffer struct {
	mu       sync.Mutex
	MaxItems int
	Dropped  int
	items    []map[string]any
}

func NewBoundedBuffer(maxItems int) *BoundedBuffer {
	if maxItems < 1 {
		maxItems = 50
	}
	return &BoundedBuffer{MaxItems: maxItems}
}

func (b *BoundedBuffer) Enqueue(payload map[string]any) {
	b.mu.Lock()
	defer b.mu.Unlock()
	if len(b.items) >= b.MaxItems {
		// Drop oldest to maintain bounded memory
		b.items = b.items[1:]
		b.Dropped++
	}
	b.items = append(b.items, payload)
}

func (b *BoundedBuffer) Flush(sendFn func(map[string]any) error) (int, error) {
	b.mu.Lock()
	pending := make([]map[string]any, len(b.items))
	copy(pending, b.items)
	b.mu.Unlock()

	sent := 0
	for i, item := range pending {
		if err := sendFn(item); err != nil {
			b.mu.Lock()
			b.items = pending[i:]
			b.mu.Unlock()
			return sent, err
		}
		sent++
	}
	b.mu.Lock()
	b.items = nil
	b.mu.Unlock()
	return sent, nil
}
