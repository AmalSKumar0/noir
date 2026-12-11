package cmd

import (
	"encoding/json"
	"fmt"
	"strconv"
	"time"

	"github.com/spf13/cobra"
	"noir-cli/internal/api"
)

func init() {
	var jsonOut bool

	// --- noir model (Phases 11 & 12) ---
	modelCmd := &cobra.Command{
		Use:   "model",
		Short: "Train, inspect, validate, deploy, rollback, and monitor local ML models",
	}
	modelCmd.PersistentFlags().BoolVar(&jsonOut, "json", false, "Output machine-readable JSON")

	var listCapability, trainCapability, rollbackCapability, name string
	var datasetID int
	listModelCmd := &cobra.Command{
		Use:   "list",
		Short: "List registered local ML models for the active project",
		RunE: func(cmd *cobra.Command, args []string) error {
			endpoint, err := projectEndpoint()
			if err != nil {
				return err
			}
			path := endpoint + "ml/models/"
			if listCapability != "" {
				path += "?capability=" + listCapability
			}
			res, err := api.NewClient().SendRequest(path, "GET", nil)
			if err != nil {
				return err
			}
			b, _ := json.MarshalIndent(res, "", "  ")
			fmt.Fprintln(cmd.OutOrStdout(), string(b))
			return nil
		},
	}
	listModelCmd.Flags().StringVar(&listCapability, "capability", "", "Filter capability: Noir-Predict or Noir-Detect")

	trainCmd := &cobra.Command{
		Use:   "train",
		Short: "Train Noir-Predict (LogisticRegression) or Noir-Detect (IsolationForest) locally from a Lab dataset",
		RunE: func(cmd *cobra.Command, args []string) error {
			endpoint, err := projectEndpoint()
			if err != nil {
				return err
			}
			payload := map[string]any{"capability": trainCapability}
			if name != "" {
				payload["name"] = name
			}
			if datasetID > 0 {
				payload["dataset_id"] = datasetID
			}
			client := api.NewClient()
			client.SetTimeout(120 * time.Second)
			res, err := client.SendRequest(endpoint+"ml/models/train/", "POST", payload)
			if err != nil {
				return err
			}
			printJSONOrSummary(cmd.OutOrStdout(), jsonOut, res, func(m map[string]any) {
				if inner, ok := m["model"].(map[string]any); ok {
					m = inner
				}
				fmt.Fprintf(cmd.OutOrStdout(), "Model #%v (%v %v) [%v] trained | state=%v | sha256=%v\n",
					m["id"], m["capability"], m["version_label"], m["algorithm"], m["lifecycle_state"], m["artifact_sha256"])
			})
			return nil
		},
	}
	trainCmd.Flags().StringVar(&trainCapability, "capability", "Noir-Predict", "Model capability: Noir-Predict or Noir-Detect")
	trainCmd.Flags().StringVar(&name, "name", "", "Optional model family name")
	trainCmd.Flags().IntVar(&datasetID, "dataset-id", 0, "Lab dataset version ID (defaults to latest)")

	inspectModelCmd := &cobra.Command{
		Use:   "inspect <model-id>",
		Short: "Inspect metrics, calibration, and audit trail for a model version",
		Args:  cobra.ExactArgs(1),
		RunE: func(cmd *cobra.Command, args []string) error {
			endpoint, err := projectEndpoint()
			if err != nil {
				return err
			}
			res, err := api.NewClient().SendRequest(fmt.Sprintf("%sml/models/%s/", endpoint, args[0]), "GET", nil)
			if err != nil {
				return err
			}
			b, _ := json.MarshalIndent(res, "", "  ")
			fmt.Fprintln(cmd.OutOrStdout(), string(b))
			return nil
		},
	}

	makeTransitionCmd := func(use, short, targetState string) *cobra.Command {
		return &cobra.Command{
			Use:   use,
			Short: short,
			Args:  cobra.ExactArgs(1),
			RunE: func(cmd *cobra.Command, args []string) error {
				endpoint, err := projectEndpoint()
				if err != nil {
					return err
				}
				res, err := api.NewClient().SendRequest(
					fmt.Sprintf("%sml/models/%s/transition/", endpoint, args[0]),
					"POST",
					map[string]any{"to_state": targetState},
				)
				if err != nil {
					return err
				}
				printJSONOrSummary(cmd.OutOrStdout(), jsonOut, res, func(m map[string]any) {
					fmt.Fprintf(cmd.OutOrStdout(), "Model #%v -> %v (champion=%v)\n", m["id"], m["lifecycle_state"], m["is_champion"])
				})
				return nil
			},
		}
	}

	approveCmd := makeTransitionCmd("approve <model-id>", "Approve a validated model for shadow or active rollout", "APPROVED")
	shadowDeployCmd := makeTransitionCmd("shadow <model-id>", "Deploy an approved model into shadow observation mode", "SHADOW_DEPLOYED")
	deployCmd := makeTransitionCmd("deploy <model-id>", "Promote an approved or shadow-deployed model to ACTIVE champion", "ACTIVE")
	quarantineCmd := makeTransitionCmd("quarantine <model-id>", "Quarantine a degraded or invalid model", "QUARANTINED")

	var championID int
	compareCmd := &cobra.Command{
		Use:   "compare <challenger-model-id>",
		Short: "Compare challenger vs champion or statistical baseline on untouched test partition",
		Args:  cobra.ExactArgs(1),
		RunE: func(cmd *cobra.Command, args []string) error {
			endpoint, err := projectEndpoint()
			if err != nil {
				return err
			}
			cid, err := strconv.Atoi(args[0])
			if err != nil {
				return fmt.Errorf("invalid model id: %w", err)
			}
			payload := map[string]any{"challenger_id": cid}
			if championID > 0 {
				payload["champion_id"] = championID
			}
			res, err := api.NewClient().SendRequest(endpoint+"ml/models/compare/", "POST", payload)
			if err != nil {
				return err
			}
			printJSONOrSummary(cmd.OutOrStdout(), jsonOut, res, func(m map[string]any) {
				fmt.Fprintf(cmd.OutOrStdout(), "Compare challenger=%v vs champion=%v | recommended=%v | %v\n",
					m["challenger"], m["champion"], m["promotion_recommended"], m["summary"])
			})
			return nil
		},
	}
	compareCmd.Flags().IntVar(&championID, "champion-id", 0, "Optional explicit champion model ID")

	rollbackCmd := &cobra.Command{
		Use:   "rollback [model-id]",
		Short: "Roll back to the previous healthy non-quarantined champion version",
		Args:  cobra.RangeArgs(0, 1),
		RunE: func(cmd *cobra.Command, args []string) error {
			endpoint, err := projectEndpoint()
			if err != nil {
				return err
			}
			payload := map[string]any{"capability": rollbackCapability}
			if len(args) == 1 {
				id, err := strconv.Atoi(args[0])
				if err != nil {
					return fmt.Errorf("invalid model id: %w", err)
				}
				payload["model_id"] = id
			}
			res, err := api.NewClient().SendRequest(endpoint+"ml/models/rollback/", "POST", payload)
			if err != nil {
				return err
			}
			printJSONOrSummary(cmd.OutOrStdout(), jsonOut, res, func(m map[string]any) {
				fmt.Fprintf(cmd.OutOrStdout(), "Rolled back to Model #%v (%v) [%v]\n",
					m["id"], m["version_label"], m["lifecycle_state"])
			})
			return nil
		},
	}
	rollbackCmd.Flags().StringVar(&rollbackCapability, "capability", "Noir-Predict", "Capability to roll back")

	var autoQuarantine bool
	monitorCmd := &cobra.Command{
		Use:   "monitor <model-id>",
		Short: "Compute PSI/KS distribution drift and shadow prediction calibration metrics",
		Args:  cobra.ExactArgs(1),
		RunE: func(cmd *cobra.Command, args []string) error {
			endpoint, err := projectEndpoint()
			if err != nil {
				return err
			}
			res, err := api.NewClient().SendRequest(
				fmt.Sprintf("%sml/models/%s/monitor/", endpoint, args[0]),
				"POST",
				map[string]any{"auto_quarantine": autoQuarantine},
			)
			if err != nil {
				return err
			}
			printJSONOrSummary(cmd.OutOrStdout(), jsonOut, res, func(m map[string]any) {
				fmt.Fprintf(cmd.OutOrStdout(), "Monitor Report #%v: samples=%v max_psi=%v alert=%v state=%v\n%s\n",
					m["report_id"], m["sample_count"], m["max_psi"], m["alert_level"], m["model_lifecycle_state"], m["recommendation"])
			})
			return nil
		},
	}
	monitorCmd.Flags().BoolVar(&autoQuarantine, "auto-quarantine", false, "Automatically quarantine on critical drift or degradation")

	modelCmd.AddCommand(listModelCmd, trainCmd, inspectModelCmd, approveCmd, shadowDeployCmd, deployCmd, quarantineCmd, compareCmd, rollbackCmd, monitorCmd)
	rootCmd.AddCommand(modelCmd)

	// --- noir policy (Phase 13) ---
	policyCmd := &cobra.Command{
		Use:   "policy",
		Short: "Inspect and simulate Phase 13 adaptive execution policies offline",
	}
	policyCmd.PersistentFlags().BoolVar(&jsonOut, "json", false, "Output machine-readable JSON")

	var simMode string
	var simDatasetID int
	simulateCmd := &cobra.Command{
		Use:   "simulate",
		Short: "Replay a Noir Lab dataset offline to compare fixed-budget vs adaptive execution",
		RunE: func(cmd *cobra.Command, args []string) error {
			endpoint, err := projectEndpoint()
			if err != nil {
				return err
			}
			payload := map[string]any{"mode": simMode}
			if simDatasetID > 0 {
				payload["dataset_id"] = simDatasetID
			}
			client := api.NewClient()
			client.SetTimeout(120 * time.Second)
			res, err := client.SendRequest(endpoint+"ml/policies/simulate/", "POST", payload)
			if err != nil {
				return err
			}
			printJSONOrSummary(cmd.OutOrStdout(), jsonOut, res, func(m map[string]any) {
				fmt.Fprintf(cmd.OutOrStdout(), "Simulation #%v: sequences=%v baseline=%v adaptive=%v saved=%v (%v%%) missed=%v\n",
					m["id"], m["sequences_evaluated"], m["baseline_total_attempts"], m["adaptive_total_attempts"],
					m["attempts_saved"], m["savings_percent"], m["failures_missed"])
			})
			return nil
		},
	}
	simulateCmd.Flags().StringVar(&simMode, "mode", "STATISTICAL_ADAPTIVE", "Simulation mode: STATISTICAL_ADAPTIVE or ML_ADAPTIVE")
	simulateCmd.Flags().IntVar(&simDatasetID, "dataset-id", 0, "Lab dataset ID")

	policyInspectCmd := &cobra.Command{
		Use:   "inspect",
		Short: "Show configured adaptive policies, recent decision records, and offline simulations",
		RunE: func(cmd *cobra.Command, args []string) error {
			endpoint, err := projectEndpoint()
			if err != nil {
				return err
			}
			res, err := api.NewClient().SendRequest(endpoint+"ml/policies/", "GET", nil)
			if err != nil {
				return err
			}
			b, _ := json.MarshalIndent(res, "", "  ")
			fmt.Fprintln(cmd.OutOrStdout(), string(b))
			return nil
		},
	}

	policyCmd.AddCommand(simulateCmd, policyInspectCmd)
	rootCmd.AddCommand(policyCmd)

	// --- noir anomaly (Phase 14) ---
	anomalyCmd := &cobra.Command{
		Use:   "anomaly",
		Short: "Inspect and manage Phase 14 Noir-Detect baselines and anomaly events",
	}
	anomalyCmd.PersistentFlags().BoolVar(&jsonOut, "json", false, "Output machine-readable JSON")

	anomalyListCmd := &cobra.Command{
		Use:   "list",
		Short: "List persistent anomaly events and contextual baselines",
		RunE: func(cmd *cobra.Command, args []string) error {
			endpoint, err := projectEndpoint()
			if err != nil {
				return err
			}
			res, err := api.NewClient().SendRequest(endpoint+"ml/anomalies/", "GET", nil)
			if err != nil {
				return err
			}
			b, _ := json.MarshalIndent(res, "", "  ")
			fmt.Fprintln(cmd.OutOrStdout(), string(b))
			return nil
		},
	}

	var anomAction string
	anomalyActionCmd := &cobra.Command{
		Use:   "action <event-id>",
		Short: "Acknowledge, resolve, or dismiss an anomaly event",
		Args:  cobra.ExactArgs(1),
		RunE: func(cmd *cobra.Command, args []string) error {
			endpoint, err := projectEndpoint()
			if err != nil {
				return err
			}
			res, err := api.NewClient().SendRequest(
				fmt.Sprintf("%sml/anomalies/%s/action/", endpoint, args[0]),
				"POST",
				map[string]any{"action": anomAction},
			)
			if err != nil {
				return err
			}
			printJSONOrSummary(cmd.OutOrStdout(), jsonOut, res, func(m map[string]any) {
				fmt.Fprintf(cmd.OutOrStdout(), "Anomaly #%v (%v) -> %v\n", m["id"], m["anomaly_type"], m["status"])
			})
			return nil
		},
	}
	anomalyActionCmd.Flags().StringVar(&anomAction, "action", "acknowledge", "Action: acknowledge, resolve, or dismiss")

	anomalyCmd.AddCommand(anomalyListCmd, anomalyActionCmd)
	rootCmd.AddCommand(anomalyCmd)
}
