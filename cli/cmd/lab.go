package cmd

import (
	"fmt"
	"strings"
	"time"

	"github.com/spf13/cobra"
	"noir-cli/internal/api"
)

func init() {
	var jsonOut bool
	labCmd := &cobra.Command{
		Use:   "lab",
		Short: "Interact with Noir Lab scenarios, campaigns, and versioned ML datasets",
	}
	labCmd.PersistentFlags().BoolVar(&jsonOut, "json", false, "Output machine-readable JSON")

	scenariosCmd := &cobra.Command{
		Use:   "scenarios",
		Short: "List supported Noir Lab application variants, scenarios, and profiles",
		RunE: func(cmd *cobra.Command, args []string) error {
			endpoint, err := projectEndpoint()
			if err != nil {
				return err
			}
			res, err := api.NewClient().SendRequest(endpoint+"lab/scenarios/", "GET", nil)
			if err != nil {
				return err
			}
			printJSONOrSummary(cmd.OutOrStdout(), jsonOut, res, func(m map[string]any) {
				fmt.Fprintln(cmd.OutOrStdout(), "Noir Lab Variants & Scenarios")
				if variants, ok := m["variants"].([]any); ok {
					fmt.Fprintf(cmd.OutOrStdout(), "Variants (%d):\n", len(variants))
					for _, raw := range variants {
						if v, ok := raw.(map[string]any); ok {
							fmt.Fprintf(cmd.OutOrStdout(), "  - %v (defective=%v)\n", v["id"], v["is_defective"])
						}
					}
				}
				if scenarios, ok := m["scenarios"].([]any); ok {
					fmt.Fprintf(cmd.OutOrStdout(), "Scenarios (%d):\n", len(scenarios))
					for _, raw := range scenarios {
						if s, ok := raw.(map[string]any); ok {
							fmt.Fprintf(cmd.OutOrStdout(), "  - %v [%v -> %v]\n", s["scenario_id"], s["fault_type"], s["target_component"])
						}
					}
				}
			})
			return nil
		},
	}

	var profile, environment, variantsCSV, scenariosCSV string
	var seed, timeoutSec int
	runCmd := &cobra.Command{
		Use:   "run",
		Short: "Execute an isolated Noir Lab experiment matrix",
		RunE: func(cmd *cobra.Command, args []string) error {
			endpoint, err := projectEndpoint()
			if err != nil {
				return err
			}
			payload := map[string]any{
				"profile":     profile,
				"environment": environment,
				"seed":        seed,
			}
			if strings.TrimSpace(variantsCSV) != "" {
				payload["variants"] = strings.Split(variantsCSV, ",")
			}
			if strings.TrimSpace(scenariosCSV) != "" {
				payload["scenarios"] = strings.Split(scenariosCSV, ",")
			}
			client := api.NewClient()
			if timeoutSec > 0 {
				client.SetTimeout(time.Duration(timeoutSec) * time.Second)
			}
			res, err := client.SendRequest(endpoint+"lab/campaigns/", "POST", payload)
			if err != nil {
				return err
			}
			printJSONOrSummary(cmd.OutOrStdout(), jsonOut, res, func(m map[string]any) {
				fmt.Fprintf(cmd.OutOrStdout(), "Noir Lab Run Complete: %v runs (%v passed, %v failed)\n",
					m["runs_executed"], m["passed_runs"], m["failed_runs"])
			})
			return nil
		},
	}
	runCmd.Flags().StringVar(&profile, "profile", "smoke", "Execution profile: smoke, development, or extended")
	runCmd.Flags().StringVar(&environment, "environment", "lab-local", "Target non-production lab environment")
	runCmd.Flags().StringVar(&variantsCSV, "variants", "", "Comma-separated application variants")
	runCmd.Flags().StringVar(&scenariosCSV, "scenarios", "", "Comma-separated fault scenario IDs")
	runCmd.Flags().IntVar(&seed, "seed", 42, "Deterministic random seed")
	runCmd.Flags().IntVar(&timeoutSec, "timeout", 300, "HTTP request timeout in seconds for synchronous lab runs")

	datasetCmd := &cobra.Command{
		Use:   "dataset",
		Short: "Build, validate, list, and export Noir Lab datasets",
	}

	var dsName, dsEnv, unseenVar, exportFmt string
	var dsSeed int
	dsBuildCmd := &cobra.Command{
		Use:   "build",
		Short: "Build a leakage-checked, group-partitioned Noir Lab dataset version",
		RunE: func(cmd *cobra.Command, args []string) error {
			endpoint, err := projectEndpoint()
			if err != nil {
				return err
			}
			payload := map[string]any{
				"name":        dsName,
				"environment": dsEnv,
				"seed":        dsSeed,
			}
			if unseenVar != "" {
				payload["unseen_variant"] = unseenVar
			}
			client := api.NewClient()
			client.SetTimeout(120 * time.Second)
			res, err := client.SendRequest(endpoint+"lab/datasets/", "POST", payload)
			if err != nil {
				return err
			}
			printJSONOrSummary(cmd.OutOrStdout(), jsonOut, res, func(m map[string]any) {
				fmt.Fprintf(cmd.OutOrStdout(), "Dataset #%v %v-v%v built (%v records, leakage_ok=%v)\n",
					m["id"], m["name"], m["version"], m["record_count"], m["leakage_check_passed"])
			})
			return nil
		},
	}
	dsBuildCmd.Flags().StringVar(&dsName, "name", "noir-lab-dataset", "Dataset family name")
	dsBuildCmd.Flags().StringVar(&dsEnv, "environment", "lab-local", "Source experiment environment")
	dsBuildCmd.Flags().StringVar(&unseenVar, "unseen-variant", "", "Hold out this variant into unseen_variant partition")
	dsBuildCmd.Flags().IntVar(&dsSeed, "seed", 42, "Seed recorded in dataset manifest")

	dsValidateCmd := &cobra.Command{
		Use:   "validate <dataset-id>",
		Short: "Run anti-leakage validation checks on a Noir Lab dataset",
		Args:  cobra.ExactArgs(1),
		RunE: func(cmd *cobra.Command, args []string) error {
			endpoint, err := projectEndpoint()
			if err != nil {
				return err
			}
			res, err := api.NewClient().SendRequest(fmt.Sprintf("%slab/datasets/%s/validate/", endpoint, args[0]), "POST", map[string]any{})
			if err != nil {
				return err
			}
			printJSONOrSummary(cmd.OutOrStdout(), jsonOut, res, func(m map[string]any) {
				fmt.Fprintf(cmd.OutOrStdout(), "Dataset #%v validation: leakage_check_passed=%v\n",
					m["dataset_id"], m["leakage_check_passed"])
			})
			return nil
		},
	}

	dsExportCmd := &cobra.Command{
		Use:   "export <dataset-id>",
		Short: "Export a Noir Lab dataset in jsonl or csv format",
		Args:  cobra.ExactArgs(1),
		RunE: func(cmd *cobra.Command, args []string) error {
			endpoint, err := projectEndpoint()
			if err != nil {
				return err
			}
			res, err := api.NewClient().SendRequest(
				fmt.Sprintf("%slab/datasets/%s/export/?export_format=%s", endpoint, args[0], exportFmt),
				"GET",
				nil,
			)
			if err != nil {
				return err
			}
			printJSONOrSummary(cmd.OutOrStdout(), jsonOut, res, func(m map[string]any) {
				fmt.Fprint(cmd.OutOrStdout(), m["content"])
			})
			return nil
		},
	}
	dsExportCmd.Flags().StringVar(&exportFmt, "format", "jsonl", "Export format: jsonl or csv")

	reportCmd := &cobra.Command{
		Use:   "report",
		Short: "List recent Noir Lab runs and dataset manifests",
		RunE: func(cmd *cobra.Command, args []string) error {
			endpoint, err := projectEndpoint()
			if err != nil {
				return err
			}
			res, err := api.NewClient().SendRequest(endpoint+"lab/datasets/", "GET", nil)
			if err != nil {
				return err
			}
			printJSONOrSummary(cmd.OutOrStdout(), jsonOut, res, func(m map[string]any) {
				fmt.Fprintf(cmd.OutOrStdout(), "%v\n", m)
			})
			return nil
		},
	}

	datasetCmd.AddCommand(dsBuildCmd, dsValidateCmd, dsExportCmd)
	var variant string
	var limit, workers, maxDelay, breakpointSeed int
	breakpointCmd := &cobra.Command{
		Use: "breakpoint", Short: "Find the latency boundary in the Noir Lab shop fixture",
		Args: cobra.NoArgs,
		RunE: func(cmd *cobra.Command, args []string) error {
			endpoint, err := projectEndpoint()
			if err != nil {
				return err
			}
			client := api.NewClient()
			client.SetTimeout(120 * time.Second)
			result, err := client.SendRequest(endpoint+"lab/breakpoint/", "POST", map[string]any{
				"variant": variant, "limit_ms": limit, "workers": workers,
				"max_delay_ms": maxDelay, "seed": breakpointSeed,
			})
			if err != nil {
				return err
			}
			printJSONOrSummary(cmd.OutOrStdout(), jsonOut, result, func(m map[string]any) {
				fmt.Fprintf(cmd.OutOrStdout(), "Lab run #%v: %v\n", m["run_id"], m["outcome"])
				if m["outcome"] == "boundary_found" {
					fmt.Fprintf(cmd.OutOrStdout(), "Passing delay: %v ms. Failing delay: %v ms. Simulated CPU workers: %d.\n", m["highest_passing_delay_ms"], m["lowest_failing_delay_ms"], workers)
				}
			})
			return nil
		},
	}
	breakpointCmd.Flags().StringVar(&variant, "variant", "healthy_v1", "Noir Lab shop variant")
	breakpointCmd.Flags().IntVar(&limit, "limit-ms", 60, "Maximum passing fixture latency")
	breakpointCmd.Flags().IntVar(&workers, "workers", 1, "Simulated CPU worker setting (0-4)")
	breakpointCmd.Flags().IntVar(&maxDelay, "max-delay-ms", 240, "Upper delay setting in multiples of 10 ms (10-400)")
	breakpointCmd.Flags().IntVar(&breakpointSeed, "seed", 42, "First repeat seed")
	labCmd.AddCommand(scenariosCmd, runCmd, datasetCmd, reportCmd, breakpointCmd)
	rootCmd.AddCommand(labCmd)
}
