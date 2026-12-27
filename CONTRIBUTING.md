# Contributing

Start with a workload someone else can reproduce. Use synthetic data and describe the decision a developer needs to make. Keep each module usable on its own. Optional scripts use Python 3.10+ and the standard library.

1. Add a failing test for the smallest observable change. Include an ambiguous case and a losing case for a new decision rule.
2. Run `python -B -X utf8 -m unittest discover -s tests -v` from the checkout. Avoid timing thresholds in unit tests.
3. For a performance claim, share units, workload, conditions, raw paired blocks, failure counts and a correctness check. Report the cost of the change and what would reverse the recommendation.
4. For distribution changes, run the [manifest and installation checks](docs/install.md). For changes in advice, rerun the [decision cases](evals/README.md).
5. Open a focused pull request. Include reproduction commands and limitations. Keep local paths, user data, production profiles and client logs out of submissions.

For a release, check the version in each manifest, rerun the examples, verify the generated report and test the archive from a fresh directory. Inspect the exact files and public metadata before tagging. Publish the archive and its SHA-256 checksum for the same commit.
