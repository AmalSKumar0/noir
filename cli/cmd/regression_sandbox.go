package cmd

import (
	"bytes"
	"context"
	"errors"
	"fmt"

	"os"
	"os/exec"
	"regexp"
	"time"
)

type approvedRunner func(context.Context, []byte, string, string) (int, error)

// Keep draining subprocess output after reaching the cap to avoid pipe deadlock.
type boundedOutput struct {
	buf      bytes.Buffer
	overflow bool
}

func (b *boundedOutput) Write(p []byte) (int, error) {
	const limit = 128 << 10
	n := min(len(p), limit-b.buf.Len())
	b.buf.Write(p[:n])
	b.overflow = b.overflow || n < len(p)
	return len(p), nil
}

func sandboxArgs(name, image, testName string) []string {
	// The image supplies approved project fixtures via /fixtures/conftest.py.
	// The only input from the checkout is the already verified byte slice.
	const script = "set -eu; cat > /tmp/test_approved.py; if [ -f /fixtures/conftest.py ]; then cp /fixtures/conftest.py /tmp/conftest.py; fi; code=0; python -m pytest -q /tmp/test_approved.py::\"$1\" --junitxml=/tmp/result.xml >/dev/null 2>&1 || code=$?; cat /tmp/result.xml; exit \"$code\""
	return []string{"create", "--pull=never", "--interactive", "--name", name, "--network=none",
		"--read-only", "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=32m,mode=1777",
		"--user", "65534:65534", "--cap-drop=ALL", "--security-opt=no-new-privileges",
		"--memory=256m", "--memory-swap=256m", "--cpus=1", "--pids-limit=64",
		"--log-driver=none", "--workdir=/tmp", "--entrypoint=/bin/sh", image, "-c", script, "pytest", testName}
}

func runSandbox(ctx context.Context, approved []byte, name, report string) (code int, err error) {
	image := os.Getenv("NOIR_REGRESSION_IMAGE")
	if !regexp.MustCompile("^sha256:[a-f0-9]{64}$").MatchString(image) {
		return -1, fmt.Errorf("NOIR_REGRESSION_IMAGE must be the sha256 image ID of a locally approved fixture image")
	}
	container := "noir-regression-" + newRequestUUID()
	create := exec.CommandContext(ctx, "docker", sandboxArgs(container, image, name)...)
	if err := create.Run(); err != nil {
		return -1, fmt.Errorf("create regression sandbox: %w", err)
	}
	defer func() {
		cleanup, cancel := context.WithTimeout(context.Background(), 15*time.Second)
		defer cancel()
		if removeErr := exec.CommandContext(cleanup, "docker", "rm", "-fv", container).Run(); removeErr != nil {
			code, err = -1, fmt.Errorf("sandbox cleanup failed for %s: %w", container, removeErr)
		}
	}()
	var stdout boundedOutput
	run := exec.CommandContext(ctx, "docker", "start", "-ai", container)
	run.Stdin = bytes.NewReader(approved)
	run.Stdout = &stdout
	if err := run.Run(); err != nil {
		var exit *exec.ExitError
		if !errors.As(err, &exit) || ctx.Err() != nil {
			return -1, fmt.Errorf("sandbox execution interrupted: %w", err)
		}
	}
	if stdout.overflow {
		return -1, fmt.Errorf("sandbox result exceeded 128 KiB")
	}
	return run.ProcessState.ExitCode(), os.WriteFile(report, stdout.buf.Bytes(), 0600)
}
