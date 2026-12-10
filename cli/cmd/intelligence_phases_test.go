package cmd

import (
	"bytes"
	"testing"
	"time"

	"noir-cli/internal/api"
)

func TestPhase10To14CommandsRegistered(t *testing.T) {
	expected := []string{"lab", "model", "policy", "anomaly", "campaign"}
	for _, name := range expected {
		cmd, _, err := rootCmd.Find([]string{name})
		if err != nil || cmd == nil || cmd.Name() != name {
			t.Fatalf("expected root subcommand %q to be registered, got err=%v", name, err)
		}
	}

	subChecks := [][]string{
		{"lab", "scenarios"},
		{"lab", "run"},
		{"lab", "dataset", "build"},
		{"lab", "dataset", "validate"},
		{"lab", "dataset", "export"},
		{"model", "train"},
		{"model", "compare"},
		{"model", "deploy"},
		{"model", "rollback"},
		{"model", "monitor"},
		{"policy", "simulate"},
		{"policy", "inspect"},
		{"anomaly", "list"},
		{"anomaly", "action"},
	}
	for _, path := range subChecks {
		cmd, _, err := rootCmd.Find(path)
		if err != nil || cmd == nil || cmd.Name() != path[len(path)-1] {
			t.Fatalf("expected subcommand %v to exist, got err=%v", path, err)
		}
	}
}

func TestCampaignStatusSummaryShowsExecutionMode(t *testing.T) {
	var buf bytes.Buffer
	printCampaignStatusSummary(&buf, map[string]any{
		"id":                 4,
		"name":               "shadow-eval",
		"status":             "RUNNING",
		"strategy":           "sequential",
		"execution_mode":     "SHADOW",
		"environment":        "lab-local",
		"cleanup_status":     "not_needed",
		"attempts_completed": 2,
		"max_total_attempts": 10,
		"remaining_budget":   8,
		"passed_attempts":    2,
		"failed_attempts":    0,
		"error_attempts":     0,
	})
	out := buf.String()
	if !bytes.Contains([]byte(out), []byte("Engine mode: SHADOW")) {
		t.Fatalf("expected Engine mode in output, got:\n%s", out)
	}
}

func TestLabRunTimeoutFlagAndClientSetTimeout(t *testing.T) {
	cmd, _, err := rootCmd.Find([]string{"lab", "run"})
	if err != nil || cmd == nil {
		t.Fatalf("expected lab run command, got err=%v", err)
	}
	flag := cmd.Flags().Lookup("timeout")
	if flag == nil || flag.DefValue != "300" {
		t.Fatalf("expected lab run --timeout flag defaulting to 300, got %+v", flag)
	}

	c := api.NewClient()
	c.SetTimeout(5 * time.Minute)
	if c.HTTPClient.Timeout != 5*time.Minute {
		t.Fatalf("expected client timeout 5m, got %v", c.HTTPClient.Timeout)
	}
	c.SetTimeout(0)
	if c.HTTPClient.Timeout != 5*time.Minute {
		t.Fatalf("expected zero timeout to be ignored, got %v", c.HTTPClient.Timeout)
	}
}
