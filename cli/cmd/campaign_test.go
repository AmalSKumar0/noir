package cmd

import (
	"bytes"
	"context"
	"crypto/sha256"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

type mockCampaignServer struct {
	DispatchCalls int
	AckCalls      int
	ResultCalls   int
	CleanupCalls  int
	Digest        string
	TestsDir      string
}

func (m *mockCampaignServer) SendRequest(path, method string, data interface{}) (interface{}, error) {
	switch {
	case strings.HasSuffix(path, "runners/heartbeat/"):
		return map[string]any{"runner_uid": "cli-test", "status": "online"}, nil
	case strings.HasSuffix(path, "start/"):
		return map[string]any{"id": 1, "status": "RUNNING"}, nil
	case strings.HasSuffix(path, "dispatch/"):
		m.DispatchCalls++
		if m.DispatchCalls == 1 {
			return map[string]any{
				"action":                    "execute",
				"attempt_uid":               "11111111-1111-4111-8111-111111111111",
				"lease_token":               "22222222-2222-4222-8222-222222222222",
				"test_id":                   "test_noir_draft_1_r1",
				"digest":                    m.Digest,
				"execution_timeout_seconds": float64(30),
				"fault_lease_id":            float64(9),
			}, nil
		}
		return map[string]any{
			"action":          "stop",
			"campaign_status": "COMPLETED",
			"reason":          "All eligible fixed-budget campaign attempts completed.",
		}, nil
	case strings.HasSuffix(path, "/ack/"):
		m.AckCalls++
		return map[string]any{"status": "RUNNING"}, nil
	case strings.HasSuffix(path, "/result/"):
		m.ResultCalls++
		return map[string]any{
			"decision":        "STOP_BUDGET_EXHAUSTED",
			"campaign_status": "COMPLETED",
		}, nil
	case strings.HasSuffix(path, "cleanup/verify/"):
		m.CleanupCalls++
		return map[string]any{"status": "CLEANED"}, nil
	default:
		return map[string]any{
			"id":                 1,
			"name":               "Test Campaign",
			"status":             "COMPLETED",
			"strategy":           "sequential",
			"environment":        "development",
			"cleanup_status":     "verified",
			"attempts_completed": 1,
			"max_total_attempts": 1,
			"remaining_budget":   0,
			"passed_attempts":    1,
			"failed_attempts":    0,
			"error_attempts":     0,
		}, nil
	}
}

func TestCampaignWorkerLoopExecutesAndCompletes(t *testing.T) {
	testsDir := t.TempDir()
	testCode := "def test_noir_draft_1_r1(request):\n    assert True\n"
	testPath := filepath.Join(testsDir, "test_noir_draft_1_r1.py")
	if err := os.WriteFile(testPath, []byte(testCode), 0644); err != nil {
		t.Fatalf("write test file: %v", err)
	}
	digest := fmt.Sprintf("%x", sha256.Sum256([]byte(testCode)))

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

	mock := &mockCampaignServer{Digest: digest, TestsDir: testsDir}
	var out, errBuf bytes.Buffer
	err := runCampaignWorkerLoop(context.Background(), mock, campaignRunOptions{
		Endpoint:   "/project/1/",
		CampaignID: "1",
		TestsDir:   testsDir,
		Runner:     fakePytest,
		RunnerUID:  "cli-test",
		CommitSHA:  strings.Repeat("a", 40),
		AutoStart:  true,
		Stdout:     &out,
		Stderr:     &errBuf,
	})
	if err != nil {
		t.Fatalf("expected clean campaign completion, got %v", err)
	}
	if mock.AckCalls != 1 || mock.ResultCalls != 1 {
		t.Fatalf("expected 1 ack and 1 result call, got ack=%d result=%d", mock.AckCalls, mock.ResultCalls)
	}
	if !strings.Contains(out.String(), "COMPLETED") {
		t.Fatalf("expected COMPLETED summary, got:\n%s", out.String())
	}
}

func TestCampaignRejectsTamperedLocalTestFile(t *testing.T) {
	testsDir := t.TempDir()
	if err := os.WriteFile(filepath.Join(testsDir, "test_noir_draft_1_r1.py"), []byte("tampered"), 0644); err != nil {
		t.Fatal(err)
	}
	_, err := findApprovedCampaignFile(testsDir, "test_noir_draft_1_r1", strings.Repeat("b", 64))
	if err == nil || !strings.Contains(err.Error(), "digest mismatch") {
		t.Fatalf("expected digest mismatch error, got %v", err)
	}
}

func TestCampaignCommandsRegistered(t *testing.T) {
	for _, sub := range []string{"create", "run", "status", "pause", "resume", "cancel", "report"} {
		cmd, _, err := rootCmd.Find([]string{"campaign", sub})
		if err != nil || cmd.Name() != sub {
			t.Fatalf("expected campaign subcommand %s to be registered", sub)
		}
	}
}
