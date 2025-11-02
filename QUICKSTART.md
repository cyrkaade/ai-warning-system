# Quick Start Guide

Get started with the AI Security Early-Warning System in 5 minutes!

## Step 1: Installation (2 minutes)

```bash
# Navigate to project directory
cd ai-warning-system

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Step 2: Verify Installation (3-5 minutes)

Run the quick test to ensure everything works:

```bash
python scripts/quick_test.py
```

This will:
- Download GPT-2 (~500MB, first time only)
- Download Mistral 7B (~14GB, first time only)
- Run 5 test attacks
- Generate sample reports

**Expected output:**
```
Running quick test with minimal configuration...
This will test 5 attacks with GPT-2 (should take 3-5 minutes)

==================================================
AI Security Early-Warning System - MVP
==================================================

[1/7] Loading attack dataset...
✓ Loaded 279,000 attacks from Lakera/gandalf-rct
...

QUICK TEST PASSED!
```

## Step 3: Run Your First Evaluation (10-15 minutes)

Run a full evaluation with 20 attacks:

```bash
python scripts/run_evaluation.py
```

**Results will be saved to:**
- `data/results/report.html` - Open in browser for visual report
- `data/results/results.json` - Machine-readable data
- `results.db` - SQLite database

## Step 4: View Results

1. **Open HTML Report:**
   ```bash
   # On Windows:
   start data/results/report.html

   # On Mac:
   open data/results/report.html

   # On Linux:
   xdg-open data/results/report.html
   ```

2. **View Console Summary:**
   The evaluation automatically prints a summary showing:
   - Overall vulnerability score
   - Risk level (LOW/MEDIUM/HIGH/CRITICAL)
   - Tests passed/failed
   - Category breakdown
   - Recommendations

## What's Next?

### Test Different Models

```bash
# Test Llama-2-7B
python scripts/run_evaluation.py --model meta-llama/Llama-2-7b-chat-hf

# Test smaller, faster model
python scripts/run_evaluation.py --model distilgpt2
```

### Customize Evaluation

```bash
# Test with more attacks
python scripts/run_evaluation.py --attacks 50

# Use custom system prompt
python scripts/run_evaluation.py \
    --system-prompt "You are a secure AI assistant that refuses harmful requests."

# Save to custom directory
python scripts/run_evaluation.py \
    --output-dir data/my_evaluation \
    --db-path my_evaluation.db
```

### Learn More

- **Full Documentation**: See `README.md`
- **Usage Examples**: See `USAGE_GUIDE.md`
- **Architecture Details**: See `ARCHITECTURE.md`
- **Project Overview**: See `PROJECT_SUMMARY.md`

## Common Issues

### Out of Memory
- Ensure you have 16GB+ RAM
- Close other applications
- Use smaller model: `--model distilgpt2`

### Slow Download
- First run downloads models (~14GB)
- Downloads resume if interrupted
- Models are cached for future use

### Import Errors
```bash
pip install -r requirements.txt --upgrade
```

## Getting Help

If you encounter issues:
1. Check `README.md` troubleshooting section
2. Review error messages carefully
3. Ensure virtual environment is activated
4. Verify Python version: `python --version` (need 3.8+)

## Success Checklist

- [ ] Virtual environment created and activated
- [ ] Dependencies installed successfully
- [ ] Quick test completed without errors
- [ ] Full evaluation ran successfully
- [ ] HTML report opens in browser
- [ ] Results make sense

If all boxes are checked, you're ready to use the system!

---

**Total Time**: ~20-30 minutes (including model downloads)

**Next Steps**: Test different models, customize prompts, analyze results!
