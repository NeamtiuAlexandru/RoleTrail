from scraper import fetch_all_jobs
from db import insert_jobs
from matcher import run_semantic_matching

TARGET_KEYWORDS = [
    "python",
    "c++",
    "angular",
    "typescript",
    "c#",
    ".net",
    "software engineer",
    "software developer",
    "full stack",
    "fullstack",
    "backend",
    "frontend",
]


def run_pipeline() -> dict:
    print("[1/3] Fetching job listings...")
    jobs = fetch_all_jobs(TARGET_KEYWORDS)
    print(f"      Found {len(jobs)} candidate jobs after initial filtering.")

    print("[2/3] Saving to PostgreSQL...")
    newly_added = insert_jobs(jobs)
    print(f"      Inserted {newly_added} new jobs (duplicates ignored).")

    print("[3/3] Computing embeddings & compatibility scores...")
    stats = {}
    scored_count = run_semantic_matching(stats)
    print(f"      Scored {scored_count} pending jobs against candidate profile.")

    return {
        "candidates_found": len(jobs),
        "newly_inserted": newly_added,
        **stats,
        "pending_scored": scored_count,
    }


if __name__ == "__main__":
    run_pipeline()