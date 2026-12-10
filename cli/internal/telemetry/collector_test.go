package telemetry

import (
	"fmt"
	"testing"
	"time"
)

func TestCollectRunnerExecutionObservationsExplicitUnavailable(t *testing.T) {
	obs := CollectRunnerExecutionObservations("run-42", "test_fallback", "runner-1", 125, "passed", time.Now())
	if len(obs) < 4 {
		t.Fatalf("expected at least 4 observations, got %d", len(obs))
	}
	var foundDur, foundUnavail bool
	for _, item := range obs {
		if item.MetricName == "execution_duration_ms" {
			foundDur = true
			if item.QualityStatus != "MEASURED" || item.Value == nil || *item.Value != 125 {
				t.Fatalf("unexpected duration observation: %+v", item)
			}
		}
		if item.MetricName == "target_cpu_percent" {
			foundUnavail = true
			if item.QualityStatus != "UNAVAILABLE" || item.Value != nil {
				t.Fatalf("target_cpu_percent must be explicitly UNAVAILABLE with nil value: %+v", item)
			}
		}
	}
	if !foundDur || !foundUnavail {
		t.Fatalf("missing expected measured or unavailable observations")
	}
}

func TestBoundedBufferCapacityAndFlush(t *testing.T) {
	buf := NewBoundedBuffer(2)
	buf.Enqueue(map[string]any{"seq": 1})
	buf.Enqueue(map[string]any{"seq": 2})
	buf.Enqueue(map[string]any{"seq": 3})

	if buf.Dropped != 1 {
		t.Fatalf("expected 1 dropped item when exceeding capacity 2, got %d", buf.Dropped)
	}

	calls := 0
	sent, err := buf.Flush(func(m map[string]any) error {
		calls++
		if calls == 2 {
			return fmt.Errorf("temporary network outage")
		}
		return nil
	})
	if err == nil || sent != 1 {
		t.Fatalf("expected partial flush (1 sent) with error, got sent=%d err=%v", sent, err)
	}

	sent2, err2 := buf.Flush(func(m map[string]any) error { return nil })
	if err2 != nil || sent2 != 1 {
		t.Fatalf("expected remaining 1 item flushed, got sent=%d err=%v", sent2, err2)
	}
}
