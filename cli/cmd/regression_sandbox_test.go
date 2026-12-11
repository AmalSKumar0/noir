package cmd

import (
	"context"
	"io"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestSandboxRequiresImmutableImage(t *testing.T) {
	t.Setenv("NOIR_REGRESSION_IMAGE", "some-image:latest")
	if _, err := runSandbox(context.Background(), nil, "test_example", ""); err == nil {
		t.Fatal("accepted an unpinned fixture image")
	}
}

func TestSandboxOutputBound(t *testing.T) {
	var out boundedOutput
	payload := strings.Repeat("x", 300000)
	n, err := io.Copy(&out, strings.NewReader(payload))
	if err != nil || n != int64(len(payload)) || !out.overflow || out.buf.Len() != 128<<10 {
		t.Fatal("subprocess output was not drained and bounded")
	}
}

func TestSandboxDockerIntegration(t *testing.T) {
	if os.Getenv("NOIR_TEST_SANDBOX_IMAGE") == "" {
		t.Skip("set NOIR_TEST_SANDBOX_IMAGE to the approved-sandbox fixture image ID")
	}
	t.Setenv("NOIR_REGRESSION_IMAGE", os.Getenv("NOIR_TEST_SANDBOX_IMAGE"))
	t.Setenv("NOIR_HOST_CANARY", "host-only")
	test := []byte("def test_isolation(runner_identity):\n    import os, pathlib, socket\n    assert runner_identity['uid'] == 65534\n    assert 'NOIR_HOST_CANARY' not in os.environ\n    assert not pathlib.Path('/var/run/docker.sock').exists()\n    assert set(os.listdir('/sys/class/net')) == {'lo'}\n    assert not os.access('/', os.W_OK)\n")
	report := filepath.Join(t.TempDir(), "result.xml")
	code, err := runSandbox(context.Background(), test, "test_isolation", report)
	if err != nil {
		t.Fatal(err)
	}
	if status, msg := approvedResult(report, "test_isolation", code); status != "passed" {
		t.Fatalf("fixture execution %s: %s", status, msg)
	}
}

func TestExecutionSummaryAndFlagIsolation(t *testing.T) {
	for code, status := range map[int]string{0: "passed", 1: "failed", 2: "error", 5: "error", -1: "error", 127: "error"} {
		if got := suiteResult(context.Background(), "project", "pytest", code, 1, "").Status; got != status {
			t.Fatalf("exit %d yielded %s", code, got)
		}
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if suiteResult(ctx, "project", "pytest", 0, 0, "").Status != "error" {
		t.Fatal("cancelled test recorded as passed")
	}
	list, _, _ := rootCmd.Find([]string{"model", "list"})
	train, _, _ := rootCmd.Find([]string{"model", "train"})
	old := train.Flags().Lookup("capability").Value.String()
	defer train.Flags().Set("capability", old)
	train.Flags().Set("capability", "Noir-Detect")
	if value, _ := list.Flags().GetString("capability"); value != "" {
		t.Fatal("model list inherited train filter", value)
	}
	command, _, err := rootCmd.Find([]string{"lab", "breakpoint"})
	if err != nil || command.Name() != "breakpoint" {
		t.Fatal("missing breakpoint command")
	}
}
