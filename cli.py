import argparse
import json
from pathlib import Path
from applications.models import Answer
from cv_engine.service import generate_tailored_cv, analyze_job_gap
from pipeline_tools import update_application_status
from prefill.service import prefill_application


def main() -> None:
    parser = argparse.ArgumentParser(description="Review and track individual applications")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("analyze-gap", "shortlist", "generate-cv", "prefill", "status"):
        command = commands.add_parser(name)
        command.add_argument("job_id", type=int)
        if name == "generate-cv":
            command.add_argument("--local", action="store_true")
            command.add_argument("--preview", action="store_true")
        if name == "status":
            command.add_argument("status")
            command.add_argument("--notes", default="")
            command.add_argument("--confirmed", action="store_true")
            command.add_argument("--approved-answers", type=Path)
    args = parser.parse_args()
    match args.command:
        case "analyze-gap":
            result = analyze_job_gap(args.job_id)
        case "shortlist":
            result = update_application_status(args.job_id, "SHORTLISTED")
        case "generate-cv":
            result = generate_tailored_cv(args.job_id, local=args.local, preview=args.preview)
        case "prefill":
            result = prefill_application(args.job_id)
        case "status":
            approved = []
            if args.approved_answers:
                approved = [Answer.model_validate(item) for item in
                            json.loads(args.approved_answers.read_text(encoding="utf-8-sig"))]
            result = update_application_status(args.job_id, args.status, args.notes,
                                               args.confirmed, approved)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
