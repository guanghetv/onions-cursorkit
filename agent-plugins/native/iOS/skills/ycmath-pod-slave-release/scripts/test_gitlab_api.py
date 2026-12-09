#!/usr/bin/env python3
"""gitlab_api 单测：mock urlopen，不打真实 GitLab。"""

from __future__ import annotations

import os
import unittest
from unittest import mock
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlparse

from gitlab_api import DEFAULT_TIMEOUT_SECONDS, GitLabClient, GitLabError


def _http_response(status=200, body=b"{}"):
    resp = mock.MagicMock()
    resp.getcode.return_value = status
    resp.status = status
    resp.read.return_value = body
    resp.__enter__.return_value = resp
    resp.__exit__.return_value = False
    return resp


class TestGitLabApi(unittest.TestCase):
    def test_from_env_no_token_raises(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with mock.patch("gitlab_api.load_gitlab_config", return_value={}):
                with self.assertRaises(Exception):
                    GitLabClient.from_env()

    def test_from_env_reads_gitlab_private_token(self):
        env = {"GITLAB_PRIVATE_TOKEN": "tok-a"}
        with mock.patch.dict(os.environ, env, clear=True):
            client = GitLabClient.from_env("https://gitlab.example/")
        self.assertEqual(client.token, "tok-a")
        self.assertEqual(client.host, "https://gitlab.example")

    def test_from_env_falls_back_yc_gitlab_token(self):
        env = {"YC_GITLAB_TOKEN": "tok-b"}
        with mock.patch.dict(os.environ, env, clear=True):
            client = GitLabClient.from_env("https://gitlab.example")
        self.assertEqual(client.token, "tok-b")

    def test_from_env_reads_config_file_when_no_env(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with mock.patch(
                "gitlab_api.load_gitlab_config",
                return_value={
                    "token": "tok-file",
                    "gitlab_host": "https://gitlab.from.file",
                },
            ):
                client = GitLabClient.from_env()
        self.assertEqual(client.token, "tok-file")
        self.assertEqual(client.host, "https://gitlab.from.file")

    def test_from_env_prefers_env_over_config_file(self):
        env = {"GITLAB_PRIVATE_TOKEN": "tok-env"}
        with mock.patch.dict(os.environ, env, clear=True):
            with mock.patch(
                "gitlab_api.load_gitlab_config",
                return_value={"token": "tok-file"},
            ):
                client = GitLabClient.from_env("https://gitlab.example")
        self.assertEqual(client.token, "tok-env")

    def test_file_exists_true_on_200(self):
        client = GitLabClient("https://gitlab.example", "tok")
        with mock.patch("gitlab_api.urllib.request.urlopen", return_value=_http_response(200)):
            self.assertTrue(client.file_exists(175, "Foo/1.0.0/Foo.podspec", "master"))

    def test_file_exists_false_on_404(self):
        client = GitLabClient("https://gitlab.example", "tok")
        err = HTTPError(
            "https://gitlab.example/api/v4/x",
            404,
            "Not Found",
            hdrs=None,
            fp=mock.MagicMock(read=mock.MagicMock(return_value=b'{"message":"404"}')),
        )
        with mock.patch("gitlab_api.urllib.request.urlopen", side_effect=err):
            self.assertFalse(client.file_exists(175, "Foo/1.0.0/Foo.podspec", "master"))

    def test_create_tag_path_and_query(self):
        client = GitLabClient("https://gitlab.example", "tok")
        captured = {}

        def fake_urlopen(req, timeout=None):
            captured["url"] = req.full_url
            captured["method"] = req.get_method()
            captured["headers"] = {k.lower(): v for k, v in req.header_items()}
            captured["timeout"] = timeout
            return _http_response(201, b'{"name":"1.2.3"}')

        with mock.patch("gitlab_api.urllib.request.urlopen", side_effect=fake_urlopen):
            result = client.create_tag(99, "1.2.3", "release/x")

        self.assertEqual(result["name"], "1.2.3")
        parsed = urlparse(captured["url"])
        self.assertEqual(captured["method"], "POST")
        self.assertEqual(parsed.path, "/api/v4/projects/99/repository/tags")
        qs = parse_qs(parsed.query)
        self.assertEqual(qs.get("tag_name"), ["1.2.3"])
        self.assertEqual(qs.get("ref"), ["release/x"])
        self.assertEqual(captured["headers"].get("private-token"), "tok")
        self.assertEqual(captured["timeout"], DEFAULT_TIMEOUT_SECONDS)

    def test_request_passes_urlopen_timeout(self):
        client = GitLabClient("https://gitlab.example", "tok")
        captured = {}

        def fake_urlopen(req, timeout=None):
            captured["timeout"] = timeout
            return _http_response(200, b"{}")

        with mock.patch("gitlab_api.urllib.request.urlopen", side_effect=fake_urlopen):
            client.request("GET", "/projects/1")

        self.assertEqual(captured["timeout"], DEFAULT_TIMEOUT_SECONDS)

    def test_request_non_2xx_raises_gitlab_error(self):
        client = GitLabClient("https://gitlab.example", "tok")
        err = HTTPError(
            "https://gitlab.example/api/v4/x",
            500,
            "Server Error",
            hdrs=None,
            fp=mock.MagicMock(read=mock.MagicMock(return_value=b"boom")),
        )
        with mock.patch("gitlab_api.urllib.request.urlopen", side_effect=err):
            with self.assertRaises(GitLabError) as ctx:
                client.request("GET", "/projects/1")
        self.assertEqual(ctx.exception.status_code, 500)
        self.assertIn("boom", ctx.exception.body)

    def test_get_raw_file_encodes_path(self):
        client = GitLabClient("https://gitlab.example", "tok")
        captured = {}

        def fake_urlopen(req, timeout=None):
            captured["url"] = req.full_url
            return _http_response(200, b"s.version = \"1.0\"")

        with mock.patch("gitlab_api.urllib.request.urlopen", side_effect=fake_urlopen):
            text = client.get_raw_file(175, "YCFoo/YCFoo.podspec", "master")

        self.assertIn("s.version", text)
        parsed = urlparse(captured["url"])
        self.assertTrue(parsed.path.endswith("/repository/files/YCFoo%2FYCFoo.podspec/raw"))
        self.assertEqual(parse_qs(parsed.query).get("ref"), ["master"])


if __name__ == "__main__":
    unittest.main()
