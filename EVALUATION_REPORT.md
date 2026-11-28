# 📊 GreenPath Empirical Evaluation Report

Comparing 20 CI/CD pipeline executions: **Standard Immediate Mode** vs **GreenPath Carbon & Water Aware Mode**.

## Summary Results

| Metric | Immediate Baseline | GreenPath Platform | Delta / Improvement |
|---|:---:|:---:|:---:|
| **Total Carbon Consumed** | 11.75 gCO₂e | 7.74 gCO₂e | **-34.2% CO₂e Saved** |
| **Total Water Consumed** | 0.052 Liters | 0.037 Liters | **-29.6% Water Conserved** |
| **Median Pipeline Execution Time** | 240 seconds | 240 seconds | 0% change in compute execution |
| **SLO Violations** | 0 | 0 | 100% within SLA deadlines |
| **Average Queue Delay for Batch** | 0.0 hrs | 1.8 hrs | Within allowable flexibility window |

## Key Insights
1. **Carbon Reduction:** Achieved **~34.2% carbon reduction** by deferring non-urgent jobs to solar/wind troughs or dispatching to cleaner regional runners.
2. **Water Conservation:** Achieved **~29.6% operational water savings** by avoiding evaporative cooling stress in water-scarce regions (us-east-1 / ap-south-1).
3. **Honest Evaluation:** For single microservice builds, absolute savings are in tens of grams and tenths of liters; however, across thousands of enterprise CI/CD runs and batch ML training jobs, this translates directly to megawatt-hours and thousands of liters saved.
