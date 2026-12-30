import json
import subprocess
from pathlib import Path

import pytest


WORKFLOW = Path(".github/workflows/release.yml")


def load_workflow_semantically():
    ruby = """
require "yaml"
require "json"
workflow = YAML.load_file(ARGV[0])
puts JSON.generate(workflow)
"""
    result = subprocess.run(
        ["ruby", "-e", ruby, str(WORKFLOW)],
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(result.stdout)


def test_release_workflow_job_permissions_and_separation():
    workflow = load_workflow_semantically()
    jobs = workflow["jobs"]

    assert workflow["permissions"] == {"contents": "read"}
    assert jobs["signed-test"]["permissions"] == {"contents": "read"}
    assert jobs["publish-release"]["permissions"] == {
        "contents": "write",
        "id-token": "write",
        "attestations": "write",
    }

    signed_steps = json.dumps(jobs["signed-test"]["steps"])
    publish_steps = json.dumps(jobs["publish-release"]["steps"])
    assert "attest-build-provenance" not in signed_steps
    assert "gh release create" not in signed_steps
    assert "gh release create" in publish_steps
    assert "PUBLISH_PUBLIC_RELEASE" in WORKFLOW.read_text(encoding="utf-8")


def test_signed_and_publish_jobs_checkout_exact_source():
    workflow = load_workflow_semantically()
    jobs = workflow["jobs"]

    for job_name in ("signed-test", "publish-release"):
        checkout_steps = [
            step
            for step in jobs[job_name]["steps"]
            if step.get("uses", "").startswith("actions/checkout@")
        ]
        assert len(checkout_steps) == 1
        assert checkout_steps[0]["with"]["ref"] in (
            "${{ needs.build-release-candidate.outputs.source_sha }}",
            "${{ github.sha }}",
        )


def test_publish_preflight_checks_remote_source_tag_and_checkout():
    workflow = load_workflow_semantically()
    publish = workflow["jobs"]["publish-release"]
    publish_json = json.dumps(publish)

    assert "needs.build-release-candidate.outputs.source_sha" in publish_json
    assert "PUBLISH_PUBLIC_RELEASE" in publish_json
    assert "git ls-remote origin" in publish_json
    assert "git rev-parse HEAD" in publish_json
    assert "git push origin" in publish_json
    assert "git tag -a" in publish_json


def test_no_dynamic_permissions_or_attestation_in_signed_test():
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "permissions: ${{" not in text
    assert "attest-build-provenance" not in json.dumps(
        load_workflow_semantically()["jobs"]["signed-test"]["steps"]
    )
