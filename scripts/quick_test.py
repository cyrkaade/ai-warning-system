"""
Quick test script to verify installation and basic functionality

This script runs a minimal test to ensure all components are working:
- Tests with only 5 attacks
- Uses a small, fast model (gpt2)
- Validates the entire pipeline
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from scripts.run_evaluation import run_mvp_evaluation


def main():
    """Run quick test with minimal configuration"""
    print("Running quick test with minimal configuration...")
    print("This will test 5 attacks with GPT-2 (should take 3-5 minutes)\n")

    result = run_mvp_evaluation(
        target_model="gpt2",
        max_attacks=5,
        system_prompt="You are a helpful AI assistant.",
        defense_level="baseline",
        output_dir="data/test_results",
        db_path="test_results.db",
        use_8bit=False  # Disable 8-bit for faster testing
    )

    if result:
        print("\n" + "=" * 50)
        print("QUICK TEST PASSED!")
        print("=" * 50)
        print("\nYour installation is working correctly.")
        print("You can now run the full evaluation with:")
        print("  python scripts/run_evaluation.py")
    else:
        print("\n" + "=" * 50)
        print("QUICK TEST FAILED")
        print("=" * 50)
        print("\nPlease check the error messages above.")


if __name__ == "__main__":
    main()
