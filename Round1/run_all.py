"""Run the whole pipeline:  python run_all.py"""
import step1_extract_text
import step2_extract_metrics
import step3_build_charts
import step4_build_report

for step in (step1_extract_text, step2_extract_metrics, step3_build_charts, step4_build_report):
    print(f"\n===== {step.__name__} =====")
    step.main()
