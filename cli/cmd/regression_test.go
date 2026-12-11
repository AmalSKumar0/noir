package cmd

import (
	"bytes"
	"context"
	"crypto/sha256"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

type recordedCall struct {
	Path   string
	Method string
	Data   map[string]any
}

type fakeRegressionBackend struct {
	Digest          string
	ReviewHandler   func(attempt int, payload map[string]any) (interface{}, error)
	RecordError     error
	Calls           []recordedCall
	TimeoutAssigned time.Duration
	RecordedRuns    int
}

func (f *fakeRegressionBackend) SetTimeout(d time.Duration) {
	f.TimeoutAssigned = d
}

func (f *fakeRegressionBackend) SendRequest(path, method string, data interface{}) (interface{}, error) {
	var dataMap map[string]any
	if m, ok := data.(map[string]any); ok {
		dataMap = m
	}
	f.Calls = append(f.Calls, recordedCall{Path: path, Method: method, Data: dataMap})

	if method == "GET" {
		return map[string]any{
			"approval": map[string]any{
				"digest":   f.Digest,
				"revision": 1,
			},
		}, nil
	}
	if strings.HasSuffix(path, "review/") {
		return f.ReviewHandler(f.RecordedRuns, dataMap)
	}
	if f.RecordError != nil {
		return nil, f.RecordError
	}
	f.RecordedRuns++
	return map[string]any{"id": float64(100 + f.RecordedRuns)}, nil
}

func writeFakePytest(t *testing.T, scriptBody string) approvedRunner {
	t.Helper()
	dir := t.TempDir()
	path := filepath.Join(dir, "pytest")
	if err := os.WriteFile(path, []byte("#!/usr/bin/env bash\nset -e\n"+scriptBody), 0755); err != nil {
		t.Fatalf("write fake pytest: %v", err)
	}
	return func(ctx context.Context, data []byte, name, report string) (int, error) {
		cmd := exec.CommandContext(ctx, path, "--junitxml="+report)
		err := cmd.Run()
		if cmd.ProcessState == nil {
			return -1, err
		}
		return cmd.ProcessState.ExitCode(), nil
	}
}

func writeApprovedTestFile(t *testing.T, body string) (string, string) {
	t.Helper()
	path := filepath.Join(t.TempDir(), "test_noir_draft_1_r1.py")
	if err := os.WriteFile(path, []byte(body), 0644); err != nil {
		t.Fatalf("write test file: %v", err)
	}
	sum := fmt.Sprintf("%x", sha256.Sum256([]byte(body)))
	return path, sum
}

func TestAdaptiveLoopFixedBudgetCompletion(t *testing.T) {
	testFile, digest := writeApprovedTestFile(t, "def test_noir_draft_1_r1(request):\n    assert True\n")
	fakePytest := writeFakePytest(t, `
for arg in "$@"; do
  case "$arg" in
    --junitxml=*) REPORT="${arg#--junitxml=}" ;;
  esac
done
cat > "$REPORT" <<'XML'
<testsuites><testsuite tests="1"><testcase name="test_noir_draft_1_r1"/></testsuite></testsuites>
XML
exit 0
`)

	backend := &fakeRegressionBackend{
		Digest: digest,
		ReviewHandler: func(attempt int, payload map[string]any) (interface{}, error) {
			decision := "CONTINUE"
			if attempt >= 3 {
				decision = "STOP_BUDGET_EXHAUSTED"
			}
			return map[string]any{
				"engine_mode":      "deterministic_local_policy",
				"model_available":  false,
				"decision":         decision,
				"triggered_policy": "POLICY_TEST",
				"decision_reason":  "Fixed budget step",
				"remaining_budget": float64(3 - attempt),
			}, nil
		},
	}

	var out, errBuf bytes.Buffer
	err := executeAdaptiveRegressionLoop(context.Background(), backend, regressionRunConfig{
		Endpoint:    "/project/1/faults/1/test-drafts/0/pilot/",
		SourceID:    "1",
		Index:       "0",
		Revision:    "1",
		FilePath:    testFile,
		Environment: "linux-amd64",
		Budget:      3,
		Runner:      fakePytest,
		CommitSHA:   strings.Repeat("a", 40),
		Stdout:      &out,
		Stderr:      &errBuf,
	})
	if err != nil {
		t.Fatalf("expected clean budget completion, got %v", err)
	}
	if backend.RecordedRuns != 3 {
		t.Fatalf("expected 3 recorded runs, got %d", backend.RecordedRuns)
	}
	if !strings.Contains(out.String(), "STOP_BUDGET_EXHAUSTED") {
		t.Fatalf("expected STOP_BUDGET_EXHAUSTED in output, got:\n%s", out.String())
	}
}

func TestAdaptiveLoopStopsOnAssertionFailureAfterPass(t *testing.T) {
	testFile, digest := writeApprovedTestFile(t, "def test_noir_draft_1_r1(request):\n    assert True\n")
	counterFile := filepath.Join(t.TempDir(), "count")
	fakePytest := writeFakePytest(t, fmt.Sprintf(`
for arg in "$@"; do
  case "$arg" in
    --junitxml=*) REPORT="${arg#--junitxml=}" ;;
  esac
done
COUNT=0
if [ -f %q ]; then COUNT=$(cat %q); fi
COUNT=$((COUNT + 1))
echo "$COUNT" > %q
if [ "$COUNT" -eq 1 ]; then
  cat > "$REPORT" <<'XML'
<testsuites><testsuite tests="1"><testcase name="test_noir_draft_1_r1"/></testsuite></testsuites>
XML
  exit 0
fi
cat > "$REPORT" <<'XML'
<testsuites><testsuite tests="1"><testcase name="test_noir_draft_1_r1"><failure message="Noir expectation mismatch"/></testcase></testsuite></testsuites>
XML
exit 1
`, counterFile, counterFile, counterFile))

	backend := &fakeRegressionBackend{
		Digest: digest,
		ReviewHandler: func(attempt int, payload map[string]any) (interface{}, error) {
			decision := "CONTINUE"
			if attempt >= 2 {
				decision = "STOP_FAILURE"
			}
			return map[string]any{
				"engine_mode":      "deterministic_local_policy",
				"model_available":  false,
				"decision":         decision,
				"triggered_policy": "POLICY_ASSERTION_FAILURE",
				"decision_reason":  "Failure detected",
				"remaining_budget": float64(5 - attempt),
			}, nil
		},
	}

	var out, errBuf bytes.Buffer
	err := executeAdaptiveRegressionLoop(context.Background(), backend, regressionRunConfig{
		Endpoint:    "/project/1/faults/1/test-drafts/0/pilot/",
		SourceID:    "1",
		Index:       "0",
		Revision:    "1",
		FilePath:    testFile,
		Environment: "linux-amd64",
		Budget:      5,
		Runner:      fakePytest,
		CommitSHA:   strings.Repeat("b", 40),
		Stdout:      &out,
		Stderr:      &errBuf,
	})
	var exitErr *runExit
	if !errors.As(err, &exitErr) || exitErr.status != "failed" {
		t.Fatalf("expected runExit failed, got %v", err)
	}
	if backend.RecordedRuns != 2 {
		t.Fatalf("expected loop to stop at attempt 2, recorded %d runs", backend.RecordedRuns)
	}
}

func TestAdaptiveLoopRejectsUnapprovedDigest(t *testing.T) {
	testFile, _ := writeApprovedTestFile(t, "def test_noir_draft_1_r1(request):\n    assert True\n")
	fakePytest := writeFakePytest(t, "exit 0\n")
	backend := &fakeRegressionBackend{
		Digest: strings.Repeat("f", 64),
	}
	var out, errBuf bytes.Buffer
	err := executeAdaptiveRegressionLoop(context.Background(), backend, regressionRunConfig{
		Endpoint:  "/project/1/faults/1/test-drafts/0/pilot/",
		Revision:  "1",
		FilePath:  testFile,
		Budget:    3,
		Runner:    fakePytest,
		CommitSHA: strings.Repeat("a", 40),
		Stdout:    &out,
		Stderr:    &errBuf,
	})
	if err == nil || !strings.Contains(err.Error(), "approved revision") {
		t.Fatalf("expected digest mismatch error, got %v", err)
	}
	if backend.RecordedRuns != 0 {
		t.Fatalf("unapproved test must not execute or record runs")
	}
}

func TestAdaptiveLoopStopsOnBackendUnavailableOrInvalidDecision(t *testing.T) {
	testFile, digest := writeApprovedTestFile(t, "def test_noir_draft_1_r1(request):\n    assert True\n")
	fakePytest := writeFakePytest(t, `
for arg in "$@"; do
  case "$arg" in
    --junitxml=*) REPORT="${arg#--junitxml=}" ;;
  esac
done
cat > "$REPORT" <<'XML'
<testsuites><testsuite tests="1"><testcase name="test_noir_draft_1_r1"/></testsuite></testsuites>
XML
exit 0
`)

	// Case 1: Backend review unavailable
	backendDown := &fakeRegressionBackend{
		Digest: digest,
		ReviewHandler: func(attempt int, payload map[string]any) (interface{}, error) {
			return nil, fmt.Errorf("connection refused")
		},
	}
	var out, errBuf bytes.Buffer
	err := executeAdaptiveRegressionLoop(context.Background(), backendDown, regressionRunConfig{
		Endpoint:  "/project/1/faults/1/test-drafts/0/pilot/",
		Revision:  "1",
		FilePath:  testFile,
		Budget:    4,
		Runner:    fakePytest,
		CommitSHA: strings.Repeat("a", 40),
		Stdout:    &out,
		Stderr:    &errBuf,
	})
	if err == nil || !strings.Contains(err.Error(), "stopping safely") {
		t.Fatalf("expected safe stop on backend unavailability, got %v", err)
	}
	if backendDown.RecordedRuns != 1 {
		t.Fatalf("expected loop to stop after attempt 1 when backend review fails")
	}

	// Case 2: Invalid / unsupported future decision returned by backend
	backendInvalid := &fakeRegressionBackend{
		Digest: digest,
		ReviewHandler: func(attempt int, payload map[string]any) (interface{}, error) {
			return map[string]any{"decision": "EXPLORE_FAULT_PARAMETER"}, nil
		},
	}
	err = executeAdaptiveRegressionLoop(context.Background(), backendInvalid, regressionRunConfig{
		Endpoint:  "/project/1/faults/1/test-drafts/0/pilot/",
		Revision:  "1",
		FilePath:  testFile,
		Budget:    4,
		Runner:    fakePytest,
		CommitSHA: strings.Repeat("a", 40),
		Stdout:    &out,
		Stderr:    &errBuf,
	})
	if err == nil || !strings.Contains(err.Error(), "unsupported controller decision") {
		t.Fatalf("expected unsupported decision rejection, got %v", err)
	}
}

func TestAdaptiveLoopCancellationStopsSafely(t *testing.T) {
	testFile, digest := writeApprovedTestFile(t, "def test_noir_draft_1_r1(request):\n    assert True\n")
	fakePytest := writeFakePytest(t, "exit 0\n")
	backend := &fakeRegressionBackend{Digest: digest}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()

	var out, errBuf bytes.Buffer
	err := executeAdaptiveRegressionLoop(ctx, backend, regressionRunConfig{
		Endpoint:  "/project/1/faults/1/test-drafts/0/pilot/",
		Revision:  "1",
		FilePath:  testFile,
		Budget:    3,
		Runner:    fakePytest,
		CommitSHA: strings.Repeat("a", 40),
		Stdout:    &out,
		Stderr:    &errBuf,
	})
	var exitErr *runExit
	if !errors.As(err, &exitErr) || exitErr.status != "STOP_CANCELLED" {
		t.Fatalf("expected STOP_CANCELLED exit, got %v", err)
	}
	if backend.RecordedRuns != 0 {
		t.Fatalf("expected 0 recorded runs after immediate cancellation")
	}
}

func TestAdaptiveFlagCompatibilityValidation(t *testing.T) {
	cmd, _, err := rootCmd.Find([]string{"regression"})
	if err != nil {
		t.Fatalf("find regression command: %v", err)
	}
	if cmd.Flags().Lookup("adaptive") == nil {
		t.Fatalf("expected --adaptive flag on regression command")
	}
	if cmd.Flags().Lookup("ai-loop") == nil {
		t.Fatalf("expected backward-compatible --ai-loop flag on regression command")
	}
}

func TestAdaptiveLoopStopsOnRunnerError(t *testing.T) {
	testFile, digest := writeApprovedTestFile(t, "def test_noir_draft_1_r1(request):\n    assert True\n")
	fakePytest := writeFakePytest(t, `
for arg in "$@"; do
  case "$arg" in
    --junitxml=*) REPORT="${arg#--junitxml=}" ;;
  esac
done
cat > "$REPORT" <<'XML'
<testsuites><testsuite tests="1"><testcase name="test_noir_draft_1_r1"><error message="fixture setup failed"/></testcase></testsuite></testsuites>
XML
exit 2
`)

	backend := &fakeRegressionBackend{
		Digest: digest,
		ReviewHandler: func(attempt int, payload map[string]any) (interface{}, error) {
			return map[string]any{
				"engine_mode":      "deterministic_local_policy",
				"model_available":  false,
				"decision":         "STOP_EXECUTION_ERROR",
				"triggered_policy": "Stop On Execution Or Fixture Error",
				"decision_reason":  "Execution error",
				"remaining_budget": float64(4),
			}, nil
		},
	}

	var out, errBuf bytes.Buffer
	err := executeAdaptiveRegressionLoop(context.Background(), backend, regressionRunConfig{
		Endpoint:  "/project/1/faults/1/test-drafts/0/pilot/",
		Revision:  "1",
		FilePath:  testFile,
		Budget:    5,
		Runner:    fakePytest,
		CommitSHA: strings.Repeat("c", 40),
		Stdout:    &out,
		Stderr:    &errBuf,
	})
	var exitErr *runExit
	if !errors.As(err, &exitErr) || exitErr.status != "error" {
		t.Fatalf("expected runExit error, got %v", err)
	}
	if backend.RecordedRuns != 1 {
		t.Fatalf("expected loop to stop immediately on execution error, got %d runs", backend.RecordedRuns)
	}
}
