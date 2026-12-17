import pytest
import requests
import responses

from release import gh as gh_module
from release.gh import GitHub

RELEASES = "https://api.github.com/repos/cBioPortal/cbioportal-frontend/releases"
DROPPED = requests.ConnectionError("Remote end closed connection without response")


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(gh_module.time, "sleep", lambda _: None)


@responses.activate
def test_paginate_retries_a_dropped_connection():
    # The 2026-12-15 release died on exactly this while polling the draft.
    responses.get(RELEASES, body=DROPPED)
    responses.get(RELEASES, json=[{"name": "v7.2.10", "draft": True}])

    assert GitHub(token="t").draft_release("cBioPortal/cbioportal-frontend")["name"] == "v7.2.10"


@responses.activate
def test_get_gives_up_after_three_dropped_connections():
    for _ in range(3):
        responses.get(RELEASES, body=DROPPED)

    with pytest.raises(requests.ConnectionError):
        GitHub(token="t").get("/repos/cBioPortal/cbioportal-frontend/releases")
    assert len(responses.calls) == 3


@responses.activate
def test_post_is_not_retried():
    # It may have landed before the connection dropped; sending it again could duplicate it.
    responses.post(RELEASES, body=DROPPED)

    with pytest.raises(requests.ConnectionError):
        GitHub(token="t").post("/repos/cBioPortal/cbioportal-frontend/releases", {})
    assert len(responses.calls) == 1
