package cmd

import (
	"encoding/json"
	"fmt"
	"net/url"
	"os"
	"os/exec"
	"runtime"
	"strings"

	"github.com/spf13/cobra"
	"noir-cli/internal/api"
	"noir-cli/internal/config"
)

func gitOutput(args ...string) (string, error) {
	b, err := exec.Command("git", args...).Output()
	if err != nil {
		return "", fmt.Errorf("git %s: %w", args[0], err)
	}
	return strings.TrimSuffix(string(b), "\n"), nil
}
func projectEndpoint() (string, error) {
	id := config.GetProjectID()
	if id == "" {
		return "", fmt.Errorf("run noir connect in this workspace first")
	}
	return "/project/" + url.PathEscape(id) + "/", nil
}
func init() {
	var base, env string
	cmd := &cobra.Command{Use: "recommend --base <revision>", Short: "Select mapped tests for a pull request", Args: cobra.NoArgs, RunE: func(cmd *cobra.Command, args []string) error {
		endpoint, err := projectEndpoint()
		if err != nil {
			return err
		}
		data, err := os.ReadFile("noir.test-map.json")
		if err != nil {
			return err
		}
		var mapping map[string][]string
		if err = json.Unmarshal(data, &mapping); err != nil {
			return err
		}
		from, err := gitOutput("rev-parse", "--verify", "--end-of-options", base+"^{commit}")
		if err != nil {
			return err
		}
		head, err := gitOutput("rev-parse", "HEAD")
		if err != nil {
			return err
		}
		diff, err := gitOutput("diff", "--name-only", "--no-renames", "-z", from+"..."+head, "--")
		if err != nil {
			return err
		}
		if diff == "" {
			return fmt.Errorf("no changed files between base and HEAD")
		}
		res, err := api.NewClient().SendRequest(endpoint+"test-selection/", "POST", map[string]any{"base_commit": from, "head_commit": head, "changed_files": strings.Split(strings.TrimSuffix(diff, "\x00"), "\x00"), "test_map": mapping, "environment": env})
		if err != nil {
			return err
		}
		out, _ := json.MarshalIndent(res, "", "  ")
		fmt.Fprintln(cmd.OutOrStdout(), string(out))
		return nil
	}}
	cmd.Flags().StringVar(&base, "base", "", "Base branch or commit")
	cmd.MarkFlagRequired("base")
	cmd.Flags().StringVar(&env, "environment", runtime.GOOS+"-"+runtime.GOARCH, "JUnit environment label")
	rootCmd.AddCommand(cmd)
}
