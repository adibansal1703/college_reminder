import sys
import json
import logging
from pathlib import Path

# Add parent directory to sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from analyzer import analyze_message

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("EvalRunner")

def run_evaluation():
    eval_dir = Path(__file__).parent
    dataset_path = eval_dir / "test_messages.json"

    if not dataset_path.exists():
        logger.error(f"Dataset file not found at {dataset_path}")
        return

    with open(dataset_path, "r", encoding="utf-8") as f:
        test_cases = json.load(f)

    print("==========================================================")
    print("  COLLEGE TELEGRAM REMINDER AGENT - EVALUATION SUITE     ")
    print("==========================================================")
    print(f"Loaded {len(test_cases)} test cases.\n")

    tp = 0  # True Positives
    fp = 0  # False Positives
    fn = 0  # False Negatives
    tn = 0  # True Negatives

    deadline_found = 0
    total_deadline_cases = 0
    category_correct = 0

    results = []

    for item in test_cases:
        msg_id = item["id"]
        text = item["text"]
        exp_imp = item["expected_important"]
        has_dl = item.get("has_deadline", False)

        res = analyze_message(text)

        # Classification metrics
        if exp_imp and res.important:
            tp += 1
            status = "PASS (TP)"
        elif not exp_imp and not res.important:
            tn += 1
            status = "PASS (TN)"
        elif exp_imp and not res.important:
            fn += 1
            status = "FAIL (FN - Missed Important!)"
        else:
            fp += 1
            status = "FAIL (FP - False Alarm)"

        # Deadline evaluation
        if has_dl:
            total_deadline_cases += 1
            if res.deadline is not None:
                deadline_found += 1

        if res.category == item.get("expected_category"):
            category_correct += 1

        results.append({
            "id": msg_id,
            "desc": item["description"],
            "status": status,
            "exp_imp": exp_imp,
            "actual_imp": res.important,
            "category": res.category,
            "deadline": res.deadline,
            "summary": res.summary
        })

        print(f"Test #{msg_id:02d} [{status}] - {item['description']}")
        print(f"   Summary: {res.summary}")
        print(f"   Deadline: {res.deadline}\n")

    total_imp = tp + fn
    recall = (tp / total_imp * 100) if total_imp > 0 else 100.0
    precision = (tp / (tp + fp) * 100) if (tp + fp) > 0 else 100.0
    # Only checks that a deadline was found, not that its date and time are right.
    dl_found = (deadline_found / total_deadline_cases * 100) if total_deadline_cases > 0 else 100.0

    print("==========================================================")
    print("                    FINAL METRICS                         ")
    print("==========================================================")
    print(f"Total Test Cases      : {len(test_cases)}")
    print(f"Important Messages    : {total_imp} (TP: {tp}, FN: {fn})")
    print(f"Noise/Other Messages  : {tn + fp} (TN: {tn}, FP: {fp})")
    print("----------------------------------------------------------")
    print(f"🎯 RECALL (Goal: >= 90%)   : {recall:.1f}%  [{'SUCCESS' if recall >= 90 else 'FAIL'}]")
    print(f"🎯 PRECISION               : {precision:.1f}%")
    print(f"🎯 CATEGORY MATCH          : {category_correct}/{len(test_cases)}")
    print(f"🎯 DEADLINE FOUND          : {dl_found:.1f}%  [{'SUCCESS' if dl_found >= 80 else 'FAIL'}]")
    print("==========================================================")

if __name__ == "__main__":
    run_evaluation()
