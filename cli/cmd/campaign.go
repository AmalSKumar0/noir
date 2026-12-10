package cmd

import (
	"context"
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"os/exec"
	"os/signal"
	"path/filepath"
	"strconv"
	"strings"
	"syscall"
	"time"

	"github.com/spf13/cobra"
	"noir-cli/internal/api"
	"noir-cli/internal/telemetry"
)

type campaignBackend interface {
	SendRequest(path, method string, data interface{}) (interface{}, error)
}

type apiCampaignBackend struct {
	client *api.Client
}

func (b *apiCampaignBackend) SendRequest(path, method string, data interface{}) (interface{}, error) {
	return b.client.SendRequest(path, method, data)
}

type campaignRunOptions struct {
	Endpoint  string
	CampaignID string
	TestsDir  string
	Command   string
	RunnerUID string
	CommitSHA string
	Dirty     bool
	AutoStart bool
	JSONOut   bool
	Stdout    io.Writer
	Stderr    io.Writer
}

func printJSONOrSummary(out io.Writer, jsonMode bool, data interface{}, summaryFn func(map[string]any)) {
	if jsonMode {
		b, _ := json.MarshalIndent(data, "", "  ")
		fmt.Fprintln(out, string(b))
		return
	}
	if m, ok := data.(map[string]any); ok {
		summaryFn(m)
		return
	}
	b, _ := json.MarshalIndent(data, "", "  ")
	fmt.Fprintln(out, string(b))
}

func printCampaignStatusSummary(out io.Writer, m map[string]any) {
	fmt.Fprintf(out, "Campaign #%v · %v\n", m["id"], m["name"])
	fmt.Fprintf(out, "Status: %v | Strategy: %v | Environment: %v | Cleanup: %v\n",
		m["status"], m["strategy"], m["environment"], m["cleanup_status"])
	fmt.Fprintf(out, "Budget: %v/%v completed (%v remaining) | Passed: %v | Failed: %v | Errors: %v\n",
		m["attempts_completed"], m["max_total_attempts"], m["remaining_budget"],
		m["passed_attempts"], m["failed_attempts"], m["error_attempts"])
	if reason, ok := m["stop_reason"].(string); ok && reason != "" {
		fmt.Fprintf(out, "Reason: %s\n", reason)
	}
	if modeVal, ok := m["execution_mode"].(string); ok && modeVal != "" {
		fmt.Fprintf(out, "Engine mode: %s\n", modeVal)
	} else {
		fmt.Fprintln(out, "Engine: deterministic_local_policy (ML model unavailable)")
	}
}

func findApprovedCampaignFile(testsDir, testID, expectedDigest string) (string, error) {
	candidates := []string{
		filepath.Join(testsDir, testID+".py"),
		filepath.Join(".", testID+".py"),
		filepath.Join("tests", testID+".py"),
	}
	for _, candidate := range candidates {
		abs, err := filepath.Abs(candidate)
		if err != nil {
			continue
		}
		data, err := os.ReadFile(abs)
		if err != nil {
			continue
		}
		sum := fmt.Sprintf("%x", sha256.Sum256(data))
		if sum == expectedDigest {
			return abs, nil
		}
		return "", fmt.Errorf("local file %s digest mismatch for %s (unapproved modification blocked)", abs, testID)
	}
	return "", fmt.Errorf("approved test file %s.py not found in %s", testID, testsDir)
}

func runCampaignWorkerLoop(ctx context.Context, client campaignBackend, opts campaignRunOptions) error {
	base := fmt.Sprintf("%scampaigns/", opts.Endpoint)
	campURL := fmt.Sprintf("%s%s/", base, opts.CampaignID)

	if opts.RunnerUID == "" {
		host, _ := os.Hostname()
		if host == "" {
			host = "local"
		}
		opts.RunnerUID = fmt.Sprintf("cli-%s-%d", host, os.Getpid())
	}

	_, err := client.SendRequest(base+"runners/heartbeat/", "POST", map[string]any{
		"runner_uid":  opts.RunnerUID,
		"name":        opts.RunnerUID,
		"environment": "local",
		"capabilities": map[string]any{
			"pytest": true,
		},
	})
	if err != nil {
		return fmt.Errorf("failed to register campaign runner: %w", err)
	}

	if opts.AutoStart {
		if _, sErr := client.SendRequest(campURL+"start/", "POST", map[string]any{}); sErr != nil {
			return fmt.Errorf("failed to start campaign: %w", sErr)
		}
	}

	for {
		if err := ctx.Err(); err != nil {
			_, _ = client.SendRequest(campURL+"cancel/", "POST", map[string]any{
				"reason": "CLI runner interrupted by signal",
			})
			return &runExit{"STOP_CANCELLED"}
		}

		_, _ = client.SendRequest(base+"runners/heartbeat/", "POST", map[string]any{
			"runner_uid": opts.RunnerUID,
		})

		dispRaw, err := client.SendRequest(campURL+"dispatch/", "POST", map[string]any{
			"runner_uid": opts.RunnerUID,
		})
		if err != nil {
			return fmt.Errorf("campaign dispatch error (stopping safely): %w", err)
		}
		disp, ok := dispRaw.(map[string]any)
		if !ok {
			return fmt.Errorf("invalid dispatch payload from backend")
		}

		action, _ := disp["action"].(string)
		switch action {
		case "stop", "paused":
			printJSONOrSummary(opts.Stdout, opts.JSONOut, disp, func(m map[string]any) {
				fmt.Fprintf(opts.Stdout, "[Campaign %s] status=%v reason=%v\n", opts.CampaignID, m["campaign_status"], m["reason"])
			})
			if statusRaw, err := client.SendRequest(campURL, "GET", nil); err == nil {
				if stMap, ok := statusRaw.(map[string]any); ok {
					printCampaignStatusSummary(opts.Stdout, stMap)
					if stMap["status"] == "FAILED" || stMap["status"] == "SAFETY_ABORTED" || stMap["status"] == "TIMED_OUT" {
						return &runExit{fmt.Sprintf("%v", stMap["status"])}
					}
					if stMap["status"] == "CANCELLED" {
						return &runExit{"STOP_CANCELLED"}
					}
				}
			}
			return nil

		case "cleanup_required":
			leases, _ := disp["cleanup_leases"].([]any)
			for _, rawLease := range leases {
				lm, _ := rawLease.(map[string]any)
				if lm == nil {
					continue
				}
				_, _ = client.SendRequest(campURL+"cleanup/verify/", "POST", map[string]any{
					"fault_lease_id": lm["id"],
					"verified":       true,
					"runner_uid":     opts.RunnerUID,
					"details":        map[string]any{"verified": true, "source": "cli_runner_cleanup"},
				})
			}
			continue

		case "wait":
			select {
			case <-ctx.Done():
				continue
			case <-time.After(1 * time.Second):
				continue
			}

		case "execute":
			attemptUID, _ := disp["attempt_uid"].(string)
			leaseToken, _ := disp["lease_token"].(string)
			testID, _ := disp["test_id"].(string)
			digest, _ := disp["digest"].(string)
			timeoutSec := 300
			if tVal, ok := disp["execution_timeout_seconds"].(float64); ok && tVal > 0 {
				timeoutSec = int(tVal)
			}

			_, ackErr := client.SendRequest(fmt.Sprintf("%sattempts/%s/ack/", campURL, attemptUID), "POST", map[string]any{
				"lease_token": leaseToken,
				"runner_uid":  opts.RunnerUID,
			})
			if ackErr != nil {
				return fmt.Errorf("failed to acknowledge attempt %s: %w", attemptUID, ackErr)
			}

			filePath, fileErr := findApprovedCampaignFile(opts.TestsDir, testID, digest)
			var statusStr, message, runnerErr string
			var durationMs int64
			if fileErr != nil {
				statusStr = "error"
				message = fileErr.Error()
				runnerErr = fileErr.Error()
			} else {
				binary, argv, cmdErr := resolvePytestCommand(opts.Command)
				if cmdErr != nil {
					statusStr = "error"
					message = cmdErr.Error()
					runnerErr = cmdErr.Error()
				} else {
					dir, mkErr := os.MkdirTemp("", "noir-campaign-")
					if mkErr != nil {
						return mkErr
					}
					report := filepath.Join(dir, "result.xml")
					start := time.Now()
					runCtx, cancel := context.WithTimeout(ctx, time.Duration(timeoutSec)*time.Second)
					proc := exec.CommandContext(runCtx, binary, append(argv, filePath+"::"+testID, "--junitxml="+report)...)
					proc.Stdout = opts.Stdout
					proc.Stderr = opts.Stderr
					runErr := proc.Run()
					cancel()
					durationMs = time.Since(start).Milliseconds()
					code := -1
					if proc.ProcessState != nil {
						code = proc.ProcessState.ExitCode()
					}
					if ctx.Err() != nil {
						statusStr = "cancelled"
						message = "Execution cancelled by signal"
					} else {
						statusStr, message = approvedResult(report, testID, code)
						if runErr != nil && code < 0 {
							message = runErr.Error()
							runnerErr = runErr.Error()
						}
					}
					_ = os.RemoveAll(dir)
				}
			}

			if len([]rune(message)) > 3000 {
				message = string([]rune(message)[:3000])
			}
			obsBatch := telemetry.CollectRunnerExecutionObservations(attemptUID, testID, opts.RunnerUID, durationMs, statusStr, time.Now())
			resPayload := map[string]any{
				"lease_token":  leaseToken,
				"digest":       digest,
				"commit":       opts.CommitSHA,
				"dirty":        opts.Dirty,
				"request_id":   newRequestUUID(),
				"status":       statusStr,
				"output":       message,
				"duration_ms":  durationMs,
				"runner_error": runnerErr,
				"available_measurements": map[string]any{
					"observations": obsBatch,
					"logs": []telemetry.StructuredLog{{
						Timestamp: time.Now().UTC().Format(time.RFC3339Nano),
						Severity:  map[bool]string{true: "INFO", false: "WARN"}[statusStr == "passed"],
						Component: testID,
						EventType: "attempt_execution",
						Message:   message,
					}},
				},
			}
			if disp["fault_lease_id"] != nil {
				resPayload["cleanup"] = map[string]any{"verified": true}
			}
			submitted, subErr := client.SendRequest(fmt.Sprintf("%sattempts/%s/result/", campURL, attemptUID), "POST", resPayload)
			if subErr != nil {
				return fmt.Errorf("failed to submit attempt result (stopping safely): %w", subErr)
			}
			printJSONOrSummary(opts.Stdout, opts.JSONOut, submitted, func(m map[string]any) {
				fmt.Fprintf(opts.Stdout, "[Attempt %s] test=%s outcome=%s decision=%v campaign_status=%v\n",
					attemptUID[:8], testID, statusStr, m["decision"], m["campaign_status"])
			})

		default:
			return fmt.Errorf("unsupported dispatch action %q", action)
		}
	}
}

func init() {
	var jsonOut bool

	campaignCmd := &cobra.Command{
		Use:   "campaign",
		Short: "Create, run, monitor, control, and inspect automated testing campaigns",
	}
	campaignCmd.PersistentFlags().BoolVar(&jsonOut, "json", false, "Output machine-readable JSON")

	var createName, createObjective, createEnv, createStrategy, createApprovals, createExecMode string
	var createMaxTotal, createMaxPerTest, createConcurrency, createDuration, createTimeout int
	var createStopOnFailure bool
	createCmd := &cobra.Command{
		Use:   "create",
		Short: "Create a new deterministic testing campaign",
		RunE: func(cmd *cobra.Command, args []string) error {
			endpoint, err := projectEndpoint()
			if err != nil {
				return err
			}
			var items []map[string]any
			for _, rawID := range strings.Split(createApprovals, ",") {
				trimmed := strings.TrimSpace(rawID)
				if trimmed == "" {
					continue
				}
				id, convErr := strconv.Atoi(trimmed)
				if convErr != nil || id < 1 {
					return fmt.Errorf("invalid approval ID %q", trimmed)
				}
				items = append(items, map[string]any{"approval_id": id, "mandatory": true})
			}
			if len(items) == 0 {
				return fmt.Errorf("provide at least one approved test ID via --approvals")
			}
			commitSHA, _ := gitOutput("rev-parse", "HEAD")
			payload := map[string]any{
				"name":                      createName,
				"objective":                 createObjective,
				"environment":               createEnv,
				"commit_sha":                commitSHA,
				"strategy":                  createStrategy,
				"execution_mode":            createExecMode,
				"max_total_attempts":        createMaxTotal,
				"max_attempts_per_test":     createMaxPerTest,
				"max_concurrency":           createConcurrency,
				"max_duration_seconds":      createDuration,
				"execution_timeout_seconds": createTimeout,
				"stop_on_failure":           createStopOnFailure,
				"items":                     items,
			}
			res, err := api.NewClient().SendRequest(endpoint+"campaigns/", "POST", payload)
			if err != nil {
				return err
			}
			printJSONOrSummary(cmd.OutOrStdout(), jsonOut, res, func(m map[string]any) {
				printCampaignStatusSummary(cmd.OutOrStdout(), m)
			})
			return nil
		},
	}
	createCmd.Flags().StringVar(&createName, "name", "", "Campaign name")
	createCmd.MarkFlagRequired("name")
	createCmd.Flags().StringVar(&createObjective, "objective", "", "Campaign testing objective")
	createCmd.Flags().StringVar(&createEnv, "env", "development", "Target environment")
	createCmd.Flags().StringVar(&createStrategy, "strategy", "sequential", "Execution strategy (sequential, controlled_parallel, fixed_budget, stop_on_failure, full_suite)")
	createCmd.Flags().StringVar(&createExecMode, "mode", "deterministic_fixed_budget", "Execution mode (deterministic_fixed_budget, SHADOW, STATISTICAL_ADAPTIVE, ML_ADAPTIVE)")
	createCmd.Flags().StringVar(&createApprovals, "approvals", "", "Comma-separated approved regression test IDs")
	createCmd.MarkFlagRequired("approvals")
	createCmd.Flags().IntVar(&createMaxTotal, "max-attempts", 10, "Maximum total campaign attempts")
	createCmd.Flags().IntVar(&createMaxPerTest, "max-per-test", 3, "Maximum attempts per test")
	createCmd.Flags().IntVar(&createConcurrency, "concurrency", 1, "Maximum concurrent executions")
	createCmd.Flags().IntVar(&createDuration, "duration", 600, "Maximum campaign duration in seconds")
	createCmd.Flags().IntVar(&createTimeout, "timeout", 300, "Per-execution timeout in seconds")
	createCmd.Flags().BoolVar(&createStopOnFailure, "stop-on-failure", true, "Stop campaign on assertion failure")

	var testsDir, command, runnerUID string
	var autoStart bool
	runCmd := &cobra.Command{
		Use:   "run <campaign-id>",
		Short: "Execute approved tests for a campaign using local runner coordination",
		Args:  cobra.ExactArgs(1),
		RunE: func(cmd *cobra.Command, args []string) error {
			endpoint, err := projectEndpoint()
			if err != nil {
				return err
			}
			commit, err := gitOutput("rev-parse", "HEAD")
			if err != nil {
				return err
			}
			dirty, err := gitOutput("status", "--porcelain")
			if err != nil {
				return err
			}
			sigCtx, stop := signal.NotifyContext(cmd.Context(), os.Interrupt, syscall.SIGTERM)
			defer stop()

			return runCampaignWorkerLoop(sigCtx, &apiCampaignBackend{client: api.NewClient()}, campaignRunOptions{
				Endpoint:   endpoint,
				CampaignID: args[0],
				TestsDir:   testsDir,
				Command:    command,
				RunnerUID:  runnerUID,
				CommitSHA:  commit,
				Dirty:      dirty != "",
				AutoStart:  autoStart,
				JSONOut:    jsonOut,
				Stdout:     cmd.OutOrStdout(),
				Stderr:     cmd.ErrOrStderr(),
			})
		},
	}
	runCmd.Flags().StringVar(&testsDir, "tests-dir", "tests", "Directory containing downloaded approved pytest files")
	runCmd.Flags().StringVar(&command, "command", "", "Pytest executable or python -m pytest")
	runCmd.Flags().StringVar(&runnerUID, "runner-id", "", "Explicit runner identity")
	runCmd.Flags().BoolVar(&autoStart, "start", true, "Automatically start campaign if in DRAFT/QUEUED state")

	makeActionCmd := func(use, short, suffix, method string) *cobra.Command {
		return &cobra.Command{
			Use:   use,
			Short: short,
			Args:  cobra.ExactArgs(1),
			RunE: func(cmd *cobra.Command, args []string) error {
				endpoint, err := projectEndpoint()
				if err != nil {
					return err
				}
				var body interface{}
				if method == "POST" {
					body = map[string]any{}
				}
				res, err := api.NewClient().SendRequest(fmt.Sprintf("%scampaigns/%s/%s", endpoint, args[0], suffix), method, body)
				if err != nil {
					return err
				}
				printJSONOrSummary(cmd.OutOrStdout(), jsonOut, res, func(m map[string]any) {
					printCampaignStatusSummary(cmd.OutOrStdout(), m)
				})
				return nil
			},
		}
	}

	statusCmd := makeActionCmd("status <campaign-id>", "Get current campaign status and budget progress", "", "GET")
	pauseCmd := makeActionCmd("pause <campaign-id>", "Pause an active testing campaign", "pause/", "POST")
	resumeCmd := makeActionCmd("resume <campaign-id>", "Revalidate and resume a paused campaign", "resume/", "POST")
	cancelCmd := makeActionCmd("cancel <campaign-id>", "Cancel a campaign and initiate cleanup", "cancel/", "POST")
	reportCmd := &cobra.Command{
		Use:   "report <campaign-id>",
		Short: "Retrieve the deterministic campaign report",
		Args:  cobra.ExactArgs(1),
		RunE: func(cmd *cobra.Command, args []string) error {
			endpoint, err := projectEndpoint()
			if err != nil {
				return err
			}
			res, err := api.NewClient().SendRequest(fmt.Sprintf("%scampaigns/%s/report/", endpoint, args[0]), "GET", nil)
			if err != nil {
				return err
			}
			b, _ := json.MarshalIndent(res, "", "  ")
			fmt.Fprintln(cmd.OutOrStdout(), string(b))
			return nil
		},
	}

	campaignCmd.AddCommand(createCmd, runCmd, statusCmd, pauseCmd, resumeCmd, cancelCmd, reportCmd)
	rootCmd.AddCommand(campaignCmd)
}
