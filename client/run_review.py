
import argparse
import asyncio
import json
import logging

from client.review_orchestrator import ReviewOrchestrator

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


async def run_review(owner: str, repo: str, pull_number: int, publish: bool) -> None:
    orchestrator = ReviewOrchestrator()

    try:
        result = await orchestrator.review_pull_request(
            owner=owner,
            repo=repo,
            pull_number=pull_number,
            publish=publish,
        )

        print(json.dumps(result, indent=2))

    finally:
        await orchestrator.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="AI-powered GitHub pull request reviewer.")
    parser.add_argument("--owner", required=True, help="GitHub repository owner.")
    parser.add_argument("--repo", required=True, help="GitHub repository name.")
    parser.add_argument("--pull-number", type=int, required=True, help="GitHub pull request number.")
    parser.add_argument("--publish", action="store_true", help="Publish the AI review to GitHub.")

    args = parser.parse_args()

    asyncio.run(run_review(
        owner=args.owner,
        repo=args.repo,
        pull_number=args.pull_number,
        publish=args.publish,
    ))


if __name__ == "__main__":
    main()
