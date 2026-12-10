package cmd

import (
	"fmt"
	"os"

	"github.com/spf13/cobra"
	"noir-cli/internal/ui"
)

var localBackend bool

var rootCmd = &cobra.Command{
	Use: "noir",
	PersistentPreRunE: func(cmd *cobra.Command, args []string) error {
		if localBackend {
			return os.Setenv("NOIR_API_URL", "http://127.0.0.1:8000")
		}
		return nil
	},
	Version: "2.4.1",
	Short:   "Noir CLI - Autonomous reliability & chaos engineering agent.",
	Long:    `Noir CLI is a local-first autonomous reliability engineering agent designed to run in developer workspaces and CI/CD pipelines.`,
	Run: func(cmd *cobra.Command, args []string) {
		ui.PrintBanner()
		fmt.Println("\nRun \"noir --help\" to get started.")
	},
}

func Execute() {
	if err := rootCmd.Execute(); err != nil {
		if e, ok := err.(*runExit); ok && e.status == "error" {
			os.Exit(2)
		}
		os.Exit(1)
	}
}

func init() {
	rootCmd.PersistentFlags().BoolVar(&localBackend, "local", false, "Use the local development API on port 8000")
	rootCmd.AddCommand(connectCmd)
	rootCmd.AddCommand(initCmd)
	rootCmd.AddCommand(disconnectCmd)
	rootCmd.AddCommand(statusCmd)
	rootCmd.AddCommand(testCmd)
	rootCmd.AddCommand(scanCmd)
	rootCmd.AddCommand(analyzeCmd)
	rootCmd.AddCommand(syncCmd)
	rootCmd.AddCommand(doctorCmd)
	rootCmd.AddCommand(configCmd)
	rootCmd.AddCommand(runContainerCmd)
	rootCmd.AddCommand(loginCmd)
	rootCmd.AddCommand(whoamiCmd)
	rootCmd.AddCommand(logoutCmd)
	rootCmd.AddCommand(faultCmd)
}
