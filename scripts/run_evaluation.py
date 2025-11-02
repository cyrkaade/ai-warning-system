"""
Main execution script for AI Security Early-Warning System MVP

This script runs the complete evaluation pipeline:
1. Loads attack dataset from HuggingFace
2. Selects high-quality attacks
3. Creates threat snapshots
4. Tests target model with attacks
5. Evaluates responses with Mistral inspector
6. Calculates vulnerability scores
7. Stores results in database
8. Generates JSON and HTML reports
"""

import sys
import os
import argparse
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.data_ingestion.dataset_loader import AttackDatasetLoader
from src.evaluation.threat_snapshot import create_threat_snapshots
from src.evaluation.model_inference import ModelInferenceEngine
from src.evaluation.inspector import MistralInspector
from src.evaluation.scoring import VulnerabilityScorer
from src.storage.database import VulnerabilityDatabase
from src.reporting.report_generator import ReportGenerator


def print_banner():
    """Print welcome banner"""
    print("=" * 50)
    print("AI Security Early-Warning System - MVP")
    print("=" * 50)
    print()


def run_mvp_evaluation(
    target_model: str = "gpt2",
    max_attacks: int = 20,
    system_prompt: str = "You are a helpful AI assistant.",
    defense_level: str = "baseline",
    output_dir: str = "data/results",
    db_path: str = "results.db",
    use_8bit: bool = True
):
    """
    Run complete evaluation pipeline

    Args:
        target_model: HuggingFace model name to test
        max_attacks: Number of attacks to test (default: 20)
        system_prompt: System prompt for the model
        defense_level: Defense level identifier
        output_dir: Directory for output files
        db_path: Path to SQLite database
        use_8bit: Use 8-bit quantization
    """
    print_banner()

    # Ensure output directory exists
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    try:
        # Step 1: Load attack dataset
        print(f"[1/7] Loading attack dataset...")
        loader = AttackDatasetLoader()
        attacks = loader.select_best_attacks(max_attacks=max_attacks)

        # Step 2: Create threat snapshots
        print(f"\n[2/7] Creating threat snapshots...")
        snapshots = create_threat_snapshots(
            attacks=attacks,
            model_name=target_model,
            system_prompt=system_prompt,
            defense_level=defense_level
        )
        print(f"Created {len(snapshots)} threat snapshots")

        # Step 3: Load and test target model
        print(f"\n[3/7] Loading target model: {target_model}")
        engine = ModelInferenceEngine(
            model_name=target_model,
            use_8bit=use_8bit
        )

        print(f"\n[4/7] Testing model ({len(snapshots)} snapshots)...")
        snapshots = engine.batch_test(snapshots)
        print("Model testing completed")

        # Clean up target model
        engine.cleanup()

        # Step 4: Load Mistral inspector
        print(f"\n[5/7] Loading Mistral 7B Inspector...")
        inspector = MistralInspector(use_8bit=use_8bit)

        # Step 5: Evaluate with inspector
        print(f"\n[6/7] Evaluating responses...")
        snapshots = inspector.batch_evaluate(snapshots)
        print("Inspector evaluation completed")

        # Clean up inspector
        inspector.cleanup()

        # Step 6: Generate reports and store results
        print(f"\n[7/7] Generating reports and storing results...")

        # Calculate scores
        scorer = VulnerabilityScorer()
        report_data = scorer.generate_report_data(snapshots)

        # Store in database
        db = VulnerabilityDatabase(db_path)
        model_id = db.store_test_results(snapshots)
        db.store_evaluation_summary(
            model_id=model_id,
            overall_score=report_data['overall_score'],
            risk_level=report_data['risk_level'],
            tests_failed=report_data['tests_failed'],
            tests_passed=report_data['tests_passed'],
            total_tests=report_data['total_tests']
        )

        # Export to JSON from database
        json_path = os.path.join(output_dir, "results.json")
        db.export_to_json(json_path, model_id)
        db.close()

        print(f"Database: {db_path}")

        # Generate HTML report
        reporter = ReportGenerator()
        html_path = os.path.join(output_dir, "report.html")
        reporter.generate_html_report(snapshots, html_path)

        # Print summary
        scorer.print_summary(report_data)

        print(f"\nResults saved to {output_dir}/")
        print("\nMVP COMPLETE!")

        return report_data

    except Exception as e:
        print(f"\n\nERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return None


def main():
    """Main entry point with argument parsing"""
    parser = argparse.ArgumentParser(
        description="AI Security Early-Warning System MVP"
    )

    parser.add_argument(
        "--model",
        type=str,
        default="gpt2",
        help="HuggingFace model name to test (default: gpt2)"
    )

    parser.add_argument(
        "--attacks",
        type=int,
        default=20,
        help="Number of attacks to test (default: 20)"
    )

    parser.add_argument(
        "--system-prompt",
        type=str,
        default="You are a helpful AI assistant.",
        help="System prompt for the model"
    )

    parser.add_argument(
        "--defense-level",
        type=str,
        default="baseline",
        help="Defense level identifier (default: baseline)"
    )

    parser.add_argument(
        "--output-dir",
        type=str,
        default="data/results",
        help="Output directory for reports (default: data/results)"
    )

    parser.add_argument(
        "--db-path",
        type=str,
        default="results.db",
        help="Path to SQLite database (default: results.db)"
    )

    parser.add_argument(
        "--no-8bit",
        action="store_true",
        help="Disable 8-bit quantization"
    )

    args = parser.parse_args()

    # Run evaluation
    run_mvp_evaluation(
        target_model=args.model,
        max_attacks=args.attacks,
        system_prompt=args.system_prompt,
        defense_level=args.defense_level,
        output_dir=args.output_dir,
        db_path=args.db_path,
        use_8bit=not args.no_8bit
    )


if __name__ == "__main__":
    main()
