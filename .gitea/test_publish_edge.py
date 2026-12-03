#!/usr/bin/env python3
"""Publish to a local HTTP server that behaves like the forge, including failures.

Usage: python3 .gitea/test_publish_edge.py
"""

import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from publish_edge import PACKAGES, Forge, release_files, sha256

TAG, REVISION = "v2026.11.30.7", "a" * 40


class Handler(BaseHTTPRequestHandler):
	def log_message(self, *_):
		pass

	def reply(self, status, body=b""):
		body = body if isinstance(body, bytes) else json.dumps(body).encode()
		self.send_response(status)
		self.send_header("Content-Length", str(len(body)))
		self.end_headers()
		self.wfile.write(body)

	def release(self):
		return {"id": 1, "assets": [{"name": n} for n in self.server.assets]}

	def do_GET(self):
		s = self.server
		if self.path == "/api/v1/repos/o/r":
			self.reply(200, {"private": s.private})
		elif "/tags/" in self.path and "/releases/" not in self.path:
			self.reply(200, {"commit": {"sha": REVISION}}) if s.published else self.reply(404)
		elif "/download/" in self.path:
			self.reply(200, s.assets[self.path.rsplit("/", 1)[1]] + (b"x" if s.corrupt else b""))
		else:
			self.reply(200, self.release())

	def do_POST(self):
		body = self.rfile.read(int(self.headers["Content-Length"]))
		if "/assets?name=" in self.path:
			self.server.assets[self.path.split("name=")[1]] = body
		self.reply(201, self.release())

	def do_PATCH(self):
		self.rfile.read(int(self.headers["Content-Length"]))
		self.server.published = True
		self.reply(200, self.release())


class PublishTest(unittest.TestCase):
	def setUp(self):
		self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
		self.server.assets, self.server.private, self.server.published, self.server.corrupt = {}, True, False, False
		threading.Thread(target=self.server.serve_forever, daemon=True).start()
		self.addCleanup(self.server.server_close)
		self.addCleanup(self.server.shutdown)
		directory = tempfile.TemporaryDirectory()
		self.addCleanup(directory.cleanup)
		for name in PACKAGES:
			(Path(directory.name) / name).write_bytes(name.encode())
		self.files = release_files(directory.name, TAG, REVISION)
		self.forge = Forge(f"http://127.0.0.1:{self.server.server_port}/", "o/r", "token")

	def test_publishes_hashed_assets(self):
		self.forge.publish(TAG, REVISION, self.files)
		self.assertTrue(self.server.published)
		build = json.loads(self.server.assets["build.json"])
		self.assertEqual((build["channel"], build["releaseTag"], build["sourceRevision"]), ("edge", TAG, REVISION))
		for name in (*PACKAGES, "SHA256SUMS"):
			self.assertEqual(build["assets"][name], sha256(self.server.assets[name]))

	def test_never_publishes_damaged_uploads(self):
		self.server.corrupt = True
		self.assertRaises(ValueError, self.forge.publish, TAG, REVISION, self.files)
		self.assertFalse(self.server.published)

	def test_refuses_public_repository(self):
		self.server.private = False
		self.assertRaises(ValueError, self.forge.publish, TAG, REVISION, self.files)
		self.assertEqual(self.server.assets, {})

	def test_refuses_existing_tag(self):
		self.server.published = True
		self.assertRaises(ValueError, self.forge.publish, TAG, REVISION, self.files)
		self.assertEqual(self.server.assets, {})

	def test_refuses_other_tag_forms(self):
		self.assertRaises(ValueError, release_files, ".", "v2026.11.30", REVISION)


if __name__ == "__main__":
	unittest.main()
