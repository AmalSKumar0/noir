package cmd

import (
	"context"
	"strings"
)

// A command run represents one suite. A shell/runner failure has no assertion count.
type executionResult struct {
	Status   string `json:"status"`
	Project  string `json:"project"`
	Command  string `json:"command"`
	Total    int    `json:"total_tests"`
	Passed   int    `json:"passed_tests"`
	Failed   int    `json:"failed_tests"`
	Duration int    `json:"duration_ms"`
	Logs     string `json:"logs"`
}

func suiteResult(ctx context.Context, project, command string, exitCode, duration int, logs string) executionResult {
	if len(logs) > 2000 {
		logs = logs[len(logs)-2000:]
	}
	r := executionResult{Status: "error", Project: project, Command: command, Duration: duration, Logs: logs}
	if ctx.Err() != nil || exitCode < 0 || exitCode >= 125 {
		return r
	}
	if exitCode == 0 {
		r.Status, r.Total, r.Passed = "passed", 1, 1
	} else if exitCode == 1 || !strings.Contains(command, "pytest") {
		r.Status, r.Total, r.Failed = "failed", 1, 1
	}
	return r
}
