package cmd

import (
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/json"
	"encoding/xml"
	"fmt"
	"io"
	"os"
	"os/exec"
	"os/signal"
	"path/filepath"
	"regexp"
	"runtime"
	"strconv"
	"strings"
	"syscall"
	"time"

	"github.com/spf13/cobra"
	"noir-cli/internal/api"
	"noir-cli/internal/telemetry"
)

const maxApprovedAdaptiveBudget = 20

var enabledPhase7Decisions = map[string]bool{
	"CONTINUE":              true,
	"STOP_FAILURE":          true,
	"STOP_EXECUTION_ERROR":  true,
	"STOP_BUDGET_EXHAUSTED": true,
	"STOP_UNSAFE":           true,
	"STOP_CANCELLED":        true,
}

type junitMessage struct {
	Message string `xml:"message,attr"`
}
type junitCase struct {
	Name    string        `xml:"name,attr"`
	Failure *junitMessage `xml:"failure"`
	Error   *junitMessage `xml:"error"`
	Skipped *junitMessage `xml:"skipped"`
}

type regressionBackend interface {
	SendRequest(path, method string, data interface{}) (interface{}, error)
	SetTimeout(d time.Duration)
}

type apiRegressionBackend struct {
	client *api.Client
}

func (b *apiRegressionBackend) SendRequest(path, method string, data interface{}) (interface{}, error) {
	return b.client.SendRequest(path, method, data)
}

func (b *apiRegressionBackend) SetTimeout(d time.Duration) {
	b.client.SetTimeout(d)
}

type regressionRunConfig struct {
	Endpoint      string
	SourceID      string
	Index         string
	Revision      string
	FilePath      string
	Environment   string
	Series        string
	Attempt       int
	Budget        int
	Command       string
	CommitSHA     string
	Dirty         bool
	Stdout        io.Writer
	Stderr        io.Writer
}

func approvedResult(report, name string, code int) (string, string) {
	b, err := os.ReadFile(report)
	var suite struct {
		Cases []junitCase `xml:"testsuite>testcase"`
	}
	if err == nil && xml.Unmarshal(b, &suite) == nil && len(suite.Cases) == 1 && suite.Cases[0].Name == name {
		c := suite.Cases[0]
		switch {
		case c.Error != nil:
			return "error", c.Error.Message
		case c.Failure != nil:
			if code == 1 && strings.Contains(c.Failure.Message, "Noir expectation mismatch") {
				return "failed", c.Failure.Message
			}
			return "error", c.Failure.Message
		case c.Skipped == nil && code == 0:
			return "passed", "The observed value matched the approved expectation."
		}
	}
	return "error", fmt.Sprintf("pytest exit %d without one completed assertion", code)
}

func resolvePytestCommand(command string) (string, []string, error) {
	if command == "" {
		command = "pytest"
		for _, dir := range []string{".venv", "venv", "env"} {
			for _, rel := range []string{"bin/pytest", "Scripts/pytest.exe"} {
				candidate := filepath.Join(dir, rel)
				if info, e := os.Stat(candidate); e == nil && !info.IsDir() {
					command = candidate
					break
				}
			}
			if command != "pytest" {
				break
			}
		}
	}
	binary := strings.TrimSuffix(command, " -m pytest")
	var argv []string
	if binary != command {
		argv = []string{"-m", "pytest"}
	} else if base := strings.TrimSuffix(filepath.Base(binary), ".exe"); base != "pytest" && base != "py.test" {
		// Allow explicit executable test scripts only if named pytest/py.test
		return "", nil, fmt.Errorf("use a pytest executable or python -m pytest")
	}
	return binary, argv, nil
}

func newRequestUUID() string {
	var id [16]byte
	_, _ = rand.Read(id[:])
	id[6] = id[6]&15 | 64
	id[8] = id[8]&63 | 128
	return fmt.Sprintf("%x-%x-%x-%x-%x", id[:4], id[4:6], id[6:8], id[8:10], id[10:])
}

func validateControllerResponse(result interface{}) (map[string]any, string, error) {
	review, ok := result.(map[string]any)
	if !ok {
		return nil, "", fmt.Errorf("invalid local controller response: expected JSON object")
	}
	decision, ok := review["decision"].(string)
	if !ok || !enabledPhase7Decisions[decision] {
		return nil, "", fmt.Errorf("invalid or unsupported controller decision %q; stopping safely", review["decision"])
	}
	return review, decision, nil
}

func printControllerSummary(out io.Writer, review map[string]any, attempt, budget int) {
	engineMode, _ := review["engine_mode"].(string)
	if engineMode == "" {
		engineMode = "deterministic_local_policy"
	}
	modelAvail, _ := review["model_available"].(bool)
	modelLabel := "unavailable (deterministic local policies active)"
	if modelAvail {
		if ver, ok := review["model_version"].(string); ok && ver != "" {
			modelLabel = ver
		} else {
			modelLabel = "available"
		}
	}
	decision, _ := review["decision"].(string)
	policy, _ := review["triggered_policy"].(string)
	reason, _ := review["decision_reason"].(string)
	remaining := budget - attempt
	if rem, ok := review["remaining_budget"].(float64); ok {
		remaining = int(rem)
	}
	fmt.Fprintf(out, "[Noir Local Engine] mode=%s model=%s attempt=%d/%d remaining=%d\n",
		engineMode, modelLabel, attempt, budget, remaining)
	fmt.Fprintf(out, "[Noir Policy] decision=%s policy=%s\n", decision, policy)
	if reason != "" {
		fmt.Fprintf(out, "[Noir Reason] %s\n", reason)
	}
	formatted, _ := json.MarshalIndent(review, "", "  ")
	fmt.Fprintln(out, string(formatted))
}

func executeSingleRegressionAttempt(ctx context.Context, client regressionBackend, cfg regressionRunConfig) (bool, error) {
	if err := ctx.Err(); err != nil {
		return false, &runExit{"STOP_CANCELLED"}
	}
	response, err := client.SendRequest(cfg.Endpoint+"?revision="+cfg.Revision, "GET", nil)
	if err != nil {
		return false, err
	}
	obj, _ := response.(map[string]any)
	approval, _ := obj["approval"].(map[string]any)
	if approval == nil || approval["digest"] == nil {
		return false, fmt.Errorf("approved regression test not found for revision %s", cfg.Revision)
	}
	file, err := filepath.Abs(cfg.FilePath)
	if err != nil {
		return false, err
	}
	data, err := os.ReadFile(file)
	if err != nil {
		return false, err
	}
	digest := fmt.Sprintf("%x", sha256.Sum256(data))
	if approval["digest"] != digest {
		return false, fmt.Errorf("file must match the approved revision")
	}
	match := regexp.MustCompile(`^def (test_\w+)\(`).FindSubmatch(data)
	if match == nil {
		return false, fmt.Errorf("invalid approved test")
	}
	binary, argv, err := resolvePytestCommand(cfg.Command)
	if err != nil {
		return false, err
	}

	dir, err := os.MkdirTemp("", "noir-junit-")
	if err != nil {
		return false, err
	}
	defer os.RemoveAll(dir)
	report := filepath.Join(dir, "result.xml")
	name := string(match[1])

	start := time.Now()
	runCtx, cancel := context.WithTimeout(ctx, 5*time.Minute)
	defer cancel()
	proc := exec.CommandContext(runCtx, binary, append(argv, file+"::"+name, "--junitxml="+report)...)
	proc.Stdout = cfg.Stdout
	proc.Stderr = cfg.Stderr
	err = proc.Run()
	code := -1
	if proc.ProcessState != nil {
		code = proc.ProcessState.ExitCode()
	}

	cancelled := ctx.Err() != nil
	status, message := approvedResult(report, name, code)
	if cancelled {
		status = "error"
		message = "execution cancelled by user or signal"
	} else if err != nil && code < 0 {
		message = err.Error()
	}

	msg := []rune(message)
	if len(msg) > 3000 {
		msg = msg[:3000]
	}
	payload := map[string]any{
		"intent":      "record",
		"revision":    cfg.Revision,
		"digest":      digest,
		"commit":      cfg.CommitSHA,
		"dirty":       cfg.Dirty,
		"request_id":  newRequestUUID(),
		"duration_ms": time.Since(start).Milliseconds(),
		"status":      status,
		"output":      string(msg),
		"attempt":     cfg.Attempt,
		"environment": cfg.Environment,
	}
	if cfg.Series != "" {
		payload["series"] = cfg.Series
	}
	saved, err := client.SendRequest(cfg.Endpoint, "POST", payload)
	if err != nil {
		return false, err
	}
	fmt.Fprintln(cfg.Stdout, status, saved)

	if runObj, ok := saved.(map[string]any); ok && runObj["id"] != nil {
		if projPath, pErr := projectEndpoint(); pErr == nil {
			durMs := payload["duration_ms"].(int64)
			obsBatch := telemetry.CollectRunnerExecutionObservations(
				fmt.Sprintf("reg-%v", runObj["id"]),
				name,
				"noir-cli",
				durMs,
				status,
				time.Now(),
			)
			if _, tErr := client.SendRequest(projPath+"telemetry/ingest/", "POST", map[string]any{
				"run_id":       runObj["id"],
				"observations": obsBatch,
			}); tErr != nil {
				fmt.Fprintf(cfg.Stderr, "[Noir Telemetry Warning] run %v saved, but telemetry ingestion failed: %v\n", runObj["id"], tErr)
			}
		}
	}

	if cfg.Budget > 0 {
		run, ok := saved.(map[string]any)
		if !ok || run["id"] == nil {
			return false, fmt.Errorf("missing recorded run identifier")
		}
		client.SetTimeout(65 * time.Second)
		result, e := client.SendRequest(cfg.Endpoint+"review/", "POST", map[string]any{
			"run_id":                 run["id"],
			"limit":                  cfg.Budget,
			"cancellation_requested": cancelled,
		})
		if e != nil {
			return false, fmt.Errorf("run %v saved (%s); local controller unavailable, stopping safely: %w", run["id"], status, e)
		}
		review, decision, verr := validateControllerResponse(result)
		if verr != nil {
			return false, fmt.Errorf("run %v saved (%s); %w", run["id"], status, verr)
		}
		printControllerSummary(cfg.Stdout, review, cfg.Attempt, cfg.Budget)

		if cancelled || decision == "STOP_CANCELLED" {
			return false, &runExit{"STOP_CANCELLED"}
		}
		if decision == "STOP_UNSAFE" {
			return false, &runExit{"STOP_UNSAFE"}
		}
		if status != "passed" {
			return false, &runExit{status}
		}
		// Runner-enforced budget & status safety check: only continue if backend says CONTINUE AND attempt < budget.
		shouldRepeat := decision == "CONTINUE" && cfg.Attempt < cfg.Budget
		return shouldRepeat, nil
	}

	if cancelled {
		return false, &runExit{"STOP_CANCELLED"}
	}
	if status != "passed" {
		return false, &runExit{status}
	}
	return false, nil
}

func executeAdaptiveRegressionLoop(ctx context.Context, client regressionBackend, cfg regressionRunConfig) error {
	if cfg.Budget < 1 || cfg.Budget > maxApprovedAdaptiveBudget {
		return fmt.Errorf("approved budget must be between 1 and %d", maxApprovedAdaptiveBudget)
	}
	if cfg.Series == "" {
		var group [16]byte
		_, _ = rand.Read(group[:])
		cfg.Series = fmt.Sprintf("loop-%x", group)
	}
	for attempt := 1; attempt <= cfg.Budget; attempt++ {
		if err := ctx.Err(); err != nil {
			fmt.Fprintln(cfg.Stdout, "[Noir Policy] decision=STOP_CANCELLED reason=Execution cancelled before starting next attempt")
			return &runExit{"STOP_CANCELLED"}
		}
		cfg.Attempt = attempt
		shouldRepeat, err := executeSingleRegressionAttempt(ctx, client, cfg)
		if err != nil {
			return err
		}
		if !shouldRepeat {
			break
		}
	}
	return nil
}

func init() {
	var requirement bool
	var env, series, command string
	var attempt, aiLoop, adaptive int

	cmd := &cobra.Command{
		Use:   "regression <source-id> <criterion-index> <revision> <file>",
		Short: "Run and record an approved pytest regression with deterministic local policy control",
		Args:  cobra.ExactArgs(4),
		RunE: func(cmd *cobra.Command, args []string) error {
			endpoint, err := projectEndpoint()
			if err != nil {
				return err
			}
			for i, min := range []int{1, 0, 1} {
				v, e := strconv.Atoi(args[i])
				if e != nil || v < min {
					return fmt.Errorf("invalid %s", args[i])
				}
			}

			adaptiveChanged := cmd.Flags().Changed("adaptive")
			aiLoopChanged := cmd.Flags().Changed("ai-loop")
			if adaptiveChanged && aiLoopChanged {
				return fmt.Errorf("use either --adaptive or --ai-loop, not both")
			}

			budget := 0
			if adaptiveChanged {
				budget = adaptive
			} else if aiLoopChanged {
				budget = aiLoop
				fmt.Fprintln(cmd.ErrOrStderr(), "Note: --ai-loop is a compatibility alias for --adaptive (runs local deterministic policies without external AI).")
			}

			if budget != 0 || adaptiveChanged || aiLoopChanged {
				if budget < 1 || budget > maxApprovedAdaptiveBudget || cmd.Flags().Changed("attempt") || cmd.Flags().Changed("series") {
					return fmt.Errorf("use --adaptive 1..%d (or --ai-loop 1..%d) without --attempt or --series", maxApprovedAdaptiveBudget, maxApprovedAdaptiveBudget)
				}
			} else if attempt < 1 || attempt > 10000 || (attempt > 1 && series == "") {
				return fmt.Errorf("supply a valid attempt and a series for retries")
			}

			kind := "faults"
			if requirement {
				kind = "requirements"
			}
			endpoint += fmt.Sprintf("%s/%s/test-drafts/%s/pilot/", kind, args[0], args[1])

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

			backend := &apiRegressionBackend{client: api.NewClient()}
			cfg := regressionRunConfig{
				Endpoint:    endpoint,
				SourceID:    args[0],
				Index:       args[1],
				Revision:    args[2],
				FilePath:    args[3],
				Environment: env,
				Series:      series,
				Attempt:     attempt,
				Budget:      budget,
				Command:     command,
				CommitSHA:   commit,
				Dirty:       dirty != "",
				Stdout:      cmd.OutOrStdout(),
				Stderr:      cmd.ErrOrStderr(),
			}

			if budget > 0 {
				return executeAdaptiveRegressionLoop(sigCtx, backend, cfg)
			}
			_, err = executeSingleRegressionAttempt(sigCtx, backend, cfg)
			return err
		},
	}

	cmd.Flags().BoolVar(&requirement, "requirement", false, "Use a requirement ID")
	cmd.Flags().StringVar(&env, "environment", runtime.GOOS+"-"+runtime.GOARCH, "JUnit environment label")
	cmd.Flags().StringVar(&series, "series", "", "Shared CI job identifier")
	cmd.Flags().IntVar(&attempt, "attempt", 1, "Attempt number")
	cmd.Flags().StringVar(&command, "command", "", "Pytest executable or python -m pytest")
	cmd.Flags().IntVar(&adaptive, "adaptive", 0, "Evaluate each attempt using the local deterministic policy controller, up to 20 attempts")
	cmd.Flags().IntVar(&aiLoop, "ai-loop", 0, "Backward-compatible alias for --adaptive (local deterministic policy controller, up to 20 attempts)")
	rootCmd.AddCommand(cmd)
}

type runExit struct{ status string }

func (e *runExit) Error() string { return "regression " + e.status }
