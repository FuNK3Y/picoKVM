import asyncio
import hashlib
import json
import unittest

from mocks import ClientSession, Partition, TestCase, image
from updater import Updater

API = "https://api.github.com/repos/owner/repo/releases/latest"
URL = "https://github.com/owner/repo/releases/download/v2.0.0/firmware-ota.bin"
STORAGE = "https://objects.githubusercontent.com/release-asset?signature=1"  # Where GitHub redirects the download
IMAGE = image("v2.0.0", 9000)


def serve(tag="v2.0.0", digest=True, name="firmware-ota.bin", data=IMAGE, size=None):
    asset = {"name": name, "browser_download_url": URL, "size": size or len(IMAGE)}
    if digest:
        asset["digest"] = "sha256:" + hashlib.sha256(IMAGE).hexdigest()
    release = {"tag_name": tag, "assets": [{"name": "firmware.bin", "browser_download_url": "elsewhere", "size": 1}, asset]}
    ClientSession.served[API] = (200, json.dumps(release).encode())
    ClientSession.served[URL] = (302, b"", {"Location": STORAGE})
    ClientSession.served[STORAGE] = (200, data, {"Content-Type": "application/octet-stream", "Content-Length": len(data)})


class ReleaseTest(TestCase):
    async def test_latest_release(self):
        serve()
        release = await Updater().latest_release("owner/repo")
        self.assertEqual(release, {"version": "v2.0.0", "url": URL, "size": len(IMAGE), "sha256": hashlib.sha256(IMAGE).hexdigest()})

    async def test_follows_the_redirect_with_its_own_headers(self):
        serve()
        updater = Updater()
        await updater.install_release(await updater.latest_release("owner/repo"))
        downloads = [(url, kwargs["headers"]) for _, url, kwargs in ClientSession.requests]
        self.assertEqual([url for url, _ in downloads], [URL, STORAGE])
        for _, headers in downloads:  # aiohttp's request_raw() adds the Host of each URL
            self.assertNotIn("Host", headers)

    async def test_redirect_errors(self):
        serve()
        ClientSession.served[STORAGE] = (302, b"", {"Location": URL})  # A loop
        updater = Updater()
        with self.assertRaisesRegex(OSError, "redirected too many times"):
            await updater.install_release(await updater.latest_release("owner/repo"))
        ClientSession.served[URL] = (302, b"")  # No Location
        with self.assertRaisesRegex(OSError, "answered 302"):
            await updater.install_release(await updater.latest_release("owner/repo"))

    async def test_installs_with_or_without_digest(self):
        for digest in (True, False):
            Partition.boot()
            serve(digest=digest)
            updater = Updater()
            self.assertEqual(await updater.install_release(await updater.latest_release("owner/repo")), "v2.0.0")
            self.assertEqual(Partition.booted, "ota_1")

    async def test_refuses_bad_downloads(self):
        corrupted = bytearray(IMAGE)
        corrupted[5000] ^= 1
        for data, message in ((IMAGE[:6000], "cut off"), (bytes(corrupted), "SHA-256")):
            serve(data=data)
            updater = Updater()
            with self.assertRaisesRegex(ValueError, message):
                await updater.install_release(await updater.latest_release("owner/repo"))

    async def test_already_running(self):
        serve(tag="v1.0.0")
        updater = Updater()
        with self.assertRaisesRegex(ValueError, "Already running"):
            await updater.install_release(await updater.latest_release("owner/repo"))

    async def test_github_errors(self):
        updater = Updater()
        ClientSession.served[API] = (404, b"{}")
        with self.assertRaisesRegex(OSError, "404"):
            await updater.latest_release("owner/repo")
        serve(name="other.bin")
        with self.assertRaisesRegex(OSError, "has no firmware-ota.bin"):
            await updater.latest_release("owner/repo")
        serve()
        ClientSession.served[URL] = (404, b"")
        with self.assertRaisesRegex(OSError, "404"):
            await updater.install_release(await updater.latest_release("owner/repo"))


class CheckTest(TestCase):
    def test_newer(self):
        updater = Updater()  # Runs v1.0.0
        for version, newer in (("v2.0.0", True), ("v1.0.1", True), ("v1.0.0", False), ("v0.9.9", False), ("v1.10.0", True), ("beta", True)):
            self.assertEqual(updater.newer(version), newer, version)
        updater.version = "v1.0.0-3-gabcdef"  # A build after v1.0.0
        self.assertFalse(updater.newer("v1.0.0"))
        self.assertTrue(updater.newer("v1.0.1"))
        updater.version = "custom"
        self.assertTrue(updater.newer("v1.0.0"))
        self.assertFalse(updater.newer("custom"))

    async def test_check(self):
        serve()
        updater = Updater()
        self.assertFalse(updater.update_available)
        self.assertEqual((await updater.check("owner/repo"))["version"], "v2.0.0")
        self.assertEqual((updater.latest, updater.update_available), ("v2.0.0", True))
        serve(tag="v1.0.0")
        await updater.check("owner/repo")
        self.assertEqual((updater.latest, updater.update_available), ("v1.0.0", False))

    async def test_watch(self):
        updater = Updater()
        updater._CHECK_DELAY = 0
        updater._CHECK_INTERVAL = 0.2
        updater._CHECK_RETRY = 0.05
        ClientSession.served[API] = (403, b"{}")  # GitHub's rate limit: tried again sooner
        task = asyncio.ensure_future(updater.watch(lambda: "owner/repo", lambda: False, asyncio.Lock()))
        await asyncio.sleep(0.12)
        self.assertIsNone(updater.latest)
        serve()
        await asyncio.sleep(0.1)
        self.assertEqual((updater.latest, updater.update_available), ("v2.0.0", True))
        serve(tag="v1.0.0")
        await asyncio.sleep(0.25)  # The next day
        self.assertFalse(updater.update_available)
        self.assertIsNone(Partition.booted)  # Found, not installed
        task.cancel()

    async def test_auto_update(self):
        updater = Updater()
        updater._CHECK_DELAY = 0
        updater._CHECK_RETRY = 0.05
        restarts = []

        async def restart():
            restarts.append(Partition.booted)

        updater.restart = restart
        lock = asyncio.Lock()
        serve(tag="v1.0.0")  # Already running it: nothing to install
        task = asyncio.ensure_future(updater.watch(lambda: "owner/repo", lambda: True, lock))
        await asyncio.sleep(0.02)
        self.assertEqual((Partition.booted, restarts), (None, []))
        task.cancel()
        serve()
        await lock.acquire()  # A switch in progress: the install waits for it
        task = asyncio.ensure_future(updater.watch(lambda: "owner/repo", lambda: True, lock))
        await asyncio.sleep(0.02)
        self.assertIsNone(Partition.booted)
        lock.release()
        await asyncio.sleep(0.05)
        self.assertEqual(restarts, ["ota_1"])
        task.cancel()
        Partition.boot()
        serve(data=IMAGE[:6000])  # A failed download: tried again later
        task = asyncio.ensure_future(updater.watch(lambda: "owner/repo", lambda: True, lock))
        await asyncio.sleep(0.02)
        self.assertEqual(len(restarts), 1)
        task.cancel()


if __name__ == "__main__":
    unittest.main()
