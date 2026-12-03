#!/usr/bin/env python3
"""Publish the built packages as an immutable edge release on the private forge.

Creates a draft, uploads the files, reads them back, and only then publishes.

Usage:
	python3 .gitea/publish_edge.py <directory with the packages>

Reads RELEASE_TAG, RELEASE_TOKEN, and the GITHUB_* variables of the Actions run.
"""

import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

PACKAGES = ("eurkey-next-macos.tar.gz", "eurkey-next-linux.tar.gz", "eurkey-next-windows.zip")
TAG = re.compile(r"v\d{4}\.\d{2}\.\d{2}\.[1-9]\d*")


def sha256(data):
	return hashlib.sha256(data).hexdigest()


def release_files(directory, tag, revision):
	"""Return file name → bytes: packages, SHA256SUMS, build.json."""
	if not TAG.fullmatch(tag) or not re.fullmatch(r"[0-9a-f]{40}", revision):
		raise ValueError("invalid release identity")
	files = {name: (Path(directory) / name).read_bytes() for name in PACKAGES}
	files["SHA256SUMS"] = "".join(f"{sha256(data)}  {name}\n" for name, data in files.items()).encode()
	build = {
		"channel": "edge",
		"releaseTag": tag,
		"sourceRevision": revision,
		"assets": {name: sha256(data) for name, data in files.items()},
	}
	files["build.json"] = (json.dumps(build, indent=2) + "\n").encode()
	return files


class Forge:
	def __init__(self, server, repository, token):
		self.server, self.repository, self.token = server.rstrip("/"), repository, token
		self.api = f"{self.server}/api/v1/repos/{repository}"

	def request(self, method, url, expected, body=None):
		headers = {"Authorization": f"token {self.token}"}
		if isinstance(body, bytes):
			headers["Content-Type"] = "application/octet-stream"
		elif body is not None:
			headers["Content-Type"] = "application/json"
			body = json.dumps(body).encode()
		request = urllib.request.Request(url, data=body, headers=headers, method=method)
		try:
			with urllib.request.urlopen(request, timeout=60) as response:
				status, data = response.status, response.read()
		except urllib.error.HTTPError as error:
			error.close()
			status, data = error.code, b""
		if status != expected:
			raise ValueError(f"{method} {url}: HTTP {status}, expected {expected}")
		return data

	def json(self, method, url, expected, body=None):
		return json.loads(self.request(method, url, expected, body))

	def verify(self, release, tag, files):
		names = sorted(asset["name"] for asset in release["assets"])
		if names != sorted(files):
			raise ValueError(f"unexpected assets: {names}")
		for name, data in files.items():
			url = f"{self.server}/{self.repository}/releases/download/{tag}/{name}"
			if sha256(self.request("GET", url, 200)) != sha256(data):
				raise ValueError(f"uploaded {name} differs")

	def publish(self, tag, revision, files):
		if self.json("GET", self.api, 200)["private"] is not True:
			raise ValueError("repository is not private")
		self.request("GET", f"{self.api}/tags/{tag}", 404)
		draft = self.json("POST", f"{self.api}/releases", 201, {
			"tag_name": tag, "target_commitish": revision, "name": tag, "draft": True, "prerelease": False,
		})
		release_url = f"{self.api}/releases/{draft['id']}"
		for name, data in files.items():
			self.request("POST", f"{release_url}/assets?name={name}", 201, data)
		self.verify(self.json("GET", release_url, 200), tag, files)
		self.request("PATCH", release_url, 200, {"draft": False})
		if self.json("GET", f"{self.api}/tags/{tag}", 200)["commit"]["sha"] != revision:
			raise ValueError("tag points to another commit")
		self.verify(self.json("GET", f"{self.api}/releases/tags/{tag}", 200), tag, files)


def main():
	if len(sys.argv) != 2:
		sys.exit(__doc__)
	env = os.environ
	if env["GITHUB_EVENT_NAME"] != "push" or env["GITHUB_REF"] != "refs/heads/main":
		sys.exit("ERROR: edge releases come from pushes to main")
	tag, revision = env["RELEASE_TAG"], env["GITHUB_SHA"]
	files = release_files(sys.argv[1], tag, revision)
	Forge(env["GITHUB_SERVER_URL"], env["GITHUB_REPOSITORY"], env["RELEASE_TOKEN"]).publish(tag, revision, files)
	print(f"Published {tag}")


if __name__ == "__main__":
	main()
