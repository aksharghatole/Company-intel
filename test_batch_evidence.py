import json

import pandas as pd

from batch import evidence_dataframe


def test_evidence_export_preserves_observation_timestamp_and_legacy_rows():
    source = pd.DataFrame([
        {
            "company": "Acme",
            "domain": "acme.example",
            "job_evidence_json": json.dumps([{
                "category": "PLM",
                "vendor": "ENOVIA",
                "job_title": "PLM Engineer",
                "url": "https://jobs.example/1",
                "observed_at": "2026-12-02T03:00:00+00:00",
            }]),
        },
        {
            "company": "Legacy Co",
            "domain": "legacy.example",
            "job_evidence_json": json.dumps([{"category": "CAD", "vendor": "CATIA"}]),
        },
    ])

    exported = evidence_dataframe(source)

    assert "observed_at" in exported.columns
    assert exported.loc[0, "observed_at"] == "2026-12-02T03:00:00+00:00"
    assert pd.isna(exported.loc[1, "observed_at"])
    assert list(exported.columns[:2]) == ["company", "domain"]
