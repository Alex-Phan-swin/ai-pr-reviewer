
import argparse
import asyncio
import json
import logging

from client.review_orchestrator import ReviewOrchestrator


logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s",
)


async def run_review(owner: str, repo: str, pull_number: int):
    orchestrator = ReviewOrchestrator()

    result = await orchestrator.review_pull_request(
        owner=owner,
        repo=repo,
        pull_number=pull_number,
    )

    print(json.dumps(result, indent=2, default=str))


def main():
    parser = argparse.ArgumentParser(
        description="Collect GitHub pull request data using MCP."
    )

    parser.add_argument("--owner", required=True, help="GitHub repository owner.")
    parser.add_argument("--repo", required=True, help="GitHub repository name.")
    parser.add_argument(
        "--pull-number",
        type=int,
        required=True,
        help="GitHub pull request number.",
    )

    args = parser.parse_args()

    asyncio.run(
        run_review(
            owner=args.owner,
            repo=args.repo,
            pull_number=args.pull_number,
        )
    )


if __name__ == "__main__":
    main()
