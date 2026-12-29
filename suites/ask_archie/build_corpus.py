"""Rebuild the frozen documentation snapshot from local checkouts of the Apache repos.

Usage: python suites/ask_archie/build_corpus.py <folder with spark, kafka-site, airflow, iceberg>
Check out the revisions listed in REPOS first. Needs beautifulsoup4 and PyYAML.
"""

import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml
from bs4 import BeautifulSoup

HERE = Path(__file__).parent
CORPUS = HERE / "corpus"

SPARK = "https://spark.apache.org/docs/latest"
KAFKA = "https://kafka.apache.org/44"
AIRFLOW = "https://airflow.apache.org/docs/apache-airflow/stable/core-concepts"
ICEBERG = "https://iceberg.apache.org/docs/latest"

REPOS = {
    "spark": ("Apache Spark", "v4.3.0"),
    "kafka-site": ("Apache Kafka", "markdown branch, docs for 4.4"),
    "airflow": ("Apache Airflow", "3.4.1"),
    "iceberg": ("Apache Iceberg", "apache-iceberg-1.12.0"),
}

# (repo, file in the repo, public URL). Includes pages that do NOT answer any test case,
# so that finding the right page is a real test.
PAGES = [
    *(
        ("spark", f"docs/{page}.md", f"{SPARK}/{page}.html")
        for page in (
            "sql-performance-tuning",
            "tuning",
            "job-scheduling",
            "cluster-overview",
            "sql-data-sources-parquet",
        )
    ),
    *(
        ("kafka-site", f"content/en/44/{page}.md", f"{KAFKA}/{page}/")
        for page in (
            "operations/basic-kafka-operations",
            "operations/consumer-rebalance-protocol",
            "design/design",
            "getting-started/introduction",
        )
    ),
    *(
        (
            "kafka-site",
            f"content/en/44/generated/{kind}_config.html",
            f"{KAFKA}/configuration/{kind}-configs/",
        )
        for kind in ("consumer", "producer")
    ),
    *(
        ("airflow", f"airflow-core/docs/core-concepts/{page}.rst", f"{AIRFLOW}/{page}.html")
        for page in ("dag-run", "xcoms", "backfill", "tasks", "dags", "overview", "variables")
    ),
    *(
        ("iceberg", f"docs/docs/{page}.md", f"{ICEBERG}/{page}/")
        for page in (
            "evolution",
            "maintenance",
            "partitioning",
            "spark-procedures",
            "branching",
            "configuration",
            "reliability",
        )
    ),
]

HTML_TAGS = re.compile(
    r"</?(?:table|thead|tbody|tr|th|td|caption|div|code|br|p|span|a|ul|ol|li|h\d|em|b|i|pre)"
    r"(?:\s[^<>]*)?/?>",
    re.IGNORECASE,
)


def clean(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".html":
        text = BeautifulSoup(text, "html.parser").get_text(separator="\n", strip=True)
    else:
        text = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.DOTALL)  # front matter
        text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)  # licence headers
        if path.suffix == ".rst":  # licence header and other comment blocks
            text = re.sub(r"\A(?:\s*\.\. .*\n(?:[ \t]+.*\n|\n)*)+", "", text)
        text = HTML_TAGS.sub("", text)
    return re.sub(r"\n[ \t]*(?:\n[ \t]*)+\n", "\n\n", text).strip() + "\n"


def main(source_dir: Path) -> None:
    shutil.rmtree(CORPUS, ignore_errors=True)
    entries = []
    for repo, file, url in PAGES:
        text = clean(source_dir / repo / file)
        name = f"{repo}/{Path(file).stem}.txt"
        target = CORPUS / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        title = Path(file).stem.replace("_", " ").replace("-", " ").title()
        entries.append(
            {"file": name, "tool": REPOS[repo][0], "title": title, "url": url, "source": file}
        )

    sources = {}
    for repo, (tool, version) in REPOS.items():
        commit = subprocess.run(
            ["git", "-C", source_dir / repo, "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        sources[repo] = {
            "tool": tool,
            "repo": f"https://github.com/apache/{repo}",
            "version": version,
            "commit": commit,
            "licence": "Apache-2.0",
        }
        for legal in ("LICENSE", "NOTICE"):
            if (source_dir / repo / legal).exists():
                shutil.copy(source_dir / repo / legal, CORPUS / repo / legal)

    header = (
        "# Frozen documentation snapshot. Made by build_corpus.py; don't edit by hand.\n"
        "# Text is copied from the Apache projects below under the Apache License 2.0. Changes:\n"
        "# page headers, HTML tags and licence comments were removed; wording is unchanged.\n"
    )
    (CORPUS / "manifest.yaml").write_text(
        header + yaml.safe_dump({"sources": sources, "pages": entries}, sort_keys=False)
    )
    print(f"{len(entries)} pages, {sum(p.stat().st_size for p in CORPUS.rglob('*.txt')):,} bytes")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
