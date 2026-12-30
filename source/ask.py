"""Print answers for one bill image.

Run from the repo root:
    python source/ask.py data/train/bills/KESC_0008.png              all 12 questions
    python source/ask.py <image> --question "What is my due date?"   one typed question
    python source/ask.py <image> --plain     built-in answers, no answering model call
    python source/ask.py <image> --fresh     ask the model to word the answers again
"""
import argparse
import sys
from pathlib import Path

from core.answer import AnswerError, answer_bill, ask_about_bill, load_questions
from core.config import ConfigError, load_settings
from core.reader import ReadError, read_bill


def main() -> int:
    parser = argparse.ArgumentParser(description="Answer questions about one bill.")
    parser.add_argument("image", type=Path)
    parser.add_argument("--question", help="ask your own question")
    parser.add_argument("--plain", action="store_true", help="use the built-in wording")
    parser.add_argument("--fresh", action="store_true", help="ignore cached answer wording")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")  # Urdu text on a Windows console
    try:
        settings = load_settings()
        record = read_bill(settings, args.image)
        if args.question is not None:
            answer = ask_about_bill(settings, record, args.question)
            print(f"{answer.text}\n[{answer.source}] {answer.problem}")
            return 0
        questions = load_questions()
        answers = answer_bill(None if args.plain else settings, record,
                              use_cache=not args.fresh, questions=questions)
    except (ConfigError, ReadError, AnswerError) as exc:
        print(exc)
        return 1
    for answer in answers:
        print(f"\n{answer.question_id}  {questions[answer.question_id]}")
        print(f"{answer.text}\n[{answer.source}] {answer.problem}")
    worded = sum(a.source == "model" for a in answers)
    print(f"\nModel wording used for {worded} of {len(answers)} answers.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
