import asyncio
import binascii
import json
import network
import board
import sys
import config_html
import index_html
import style_css
from config import Config
from ddc_monitor import DdcMonitor


class Request:
    def __init__(self, reader, writer, headers, argument=None):
        self.reader = reader
        self.writer = writer
        self.headers = headers
        self.argument = argument  # The <input> of /api/input/switch/<input>, the <hdmi> of /api/ddc/<hdmi>


OPEN, ADMIN = False, True  # Whether a route requires admin_password, when set


class WebServer:
    _MAX_EVENT_STREAMS = 4  # Each open page holds a socket
    _EVENT_INTERVAL = 20  # s: the state is sent again at least this often, which also finds the pages gone
    _MAX_CONFIG_SIZE = 16384  # bytes

    def __init__(self, controller, metrics_provider, updater):
        self.metrics_provider = metrics_provider
        self.controller = controller
        self.updater = updater
        self._single_page_content = index_html.content.replace("{{hostname}}", Config.wireless_network["hostname"])
        self._routes = {
            ("GET", "/"): (self.single_page, OPEN),
            ("GET", "/config"): (self.config_page, ADMIN),
            ("GET", "/style.css"): (self.stylesheet, OPEN),
            ("GET", "/metrics"): (self.metrics, OPEN),
            ("GET", "/api/input"): (self.get_input, OPEN),
            ("POST", "/api/input/switch"): (self.switch_input, OPEN),  # Toggles
            ("POST", "/api/input/switch/<input>"): (self.switch_input, OPEN),
            ("GET", "/api/wifi"): (self.get_wifi, OPEN),
            ("GET", "/api/firmware"): (self.get_firmware, OPEN),
            ("POST", "/api/firmware/check_for_update"): (self.check_for_update, ADMIN),
            ("POST", "/api/firmware/install_latest"): (self.install_latest, ADMIN),
            ("POST", "/api/firmware/install_file"): (self.install_file, ADMIN),
            ("GET", "/api/events"): (self.events, OPEN),
            ("GET", "/api/config"): (self.get_config, ADMIN),
            ("POST", "/api/config"): (self.set_config, ADMIN),
            ("GET", "/api/ddc/<hdmi>"): (self.read_ddc, OPEN),
        }
        self._event_streams = 0

    async def handle_client(self, reader, writer):
        try:
            request_line = await reader.readline()
            if request_line:  # Browsers routinely open a connection and close it without sending anything
                headers = {}
                while True:
                    line = await reader.readline()
                    if line in (b"\r\n", b"\n", b""):
                        break
                    name, _, value = line.decode().partition(":")
                    headers[name.strip().lower()] = value.strip()
                await self.route(reader, writer, request_line, headers)
                await writer.drain()
        except OSError:  # The client went away
            pass
        except Exception as e:
            print("Error with client handing:", e)
            sys.print_exception(e)
        finally:
            await writer.wait_closed()

    async def route(self, reader, writer, request_line, headers):
        try:
            method, path, _ = request_line.decode("utf-8").split(" ", 2)
        except (ValueError, UnicodeError):
            self.error(writer, "400 Bad Request", "Bad Request")
            return
        path = path.rstrip("/") or "/"
        argument = None
        if path.startswith("/api/input/switch/"):
            argument = path[len("/api/input/switch/") :]
            path = "/api/input/switch/<input>" if argument in ("A", "B") else None
        elif path.startswith("/api/ddc/"):
            argument = path[len("/api/ddc/") :]
            path = "/api/ddc/<hdmi>" if argument in [str(hdmi) for hdmi in board.HDMI_DDC] else None
        handler, admin = self._routes.get((method, path), (None, OPEN))
        if handler is None:
            if any(route_path == path for _, route_path in self._routes):
                self.error(writer, "405 Method Not Allowed", "Method Not Allowed")
            else:
                self.error(writer, "404 Not Found", "404 Not Found")
        elif not admin or self.authorized(writer, headers):
            await handler(Request(reader, writer, headers, argument))

    def write_response(self, writer, status_code, content, content_type="application/json", headers={}):
        content = content.encode()
        extra_headers = "".join(f"{name}: {value}\r\n" for name, value in headers.items())
        writer.write(f"HTTP/1.1 {status_code}\r\nContent-Type: {content_type}\r\nContent-Length: {len(content)}\r\n{extra_headers}Connection: close\r\n\r\n")
        writer.write(content)

    def json_response(self, writer, status_code, data, headers={}):
        self.write_response(writer, status_code, json.dumps(data), headers=headers)

    def error(self, writer, status_code, message, headers={}):
        self.json_response(writer, status_code, {"message": message}, headers)

    def authorized(self, writer, headers):
        """Checks the request's HTTP Basic credentials against admin_password, if set; otherwise answers the request."""
        if not Config.admin_password:  # Open to the network, until one is set
            return True
        scheme, _, credentials = headers.get("authorization", "").partition(" ")
        try:
            password = binascii.a2b_base64(credentials).decode().partition(":")[2]
        except ValueError:
            password = None
        if scheme.lower() != "basic" or password != Config.admin_password:
            self.error(writer, "401 Unauthorized", "Unauthorized", {"WWW-Authenticate": 'Basic realm="picoKVM"'})
            return False
        return True

    def content_length(self, request):
        """The size of the request's body; without one, answers the request and returns None."""
        try:
            return int(request.headers["content-length"])
        except (KeyError, ValueError):
            self.error(request.writer, "411 Length Required", "Content-Length required")
            return None

    async def single_page(self, request):
        self.write_response(request.writer, "200 OK", self._single_page_content, "text/html")

    async def config_page(self, request):
        self.write_response(request.writer, "200 OK", config_html.content, "text/html")

    async def stylesheet(self, request):
        self.write_response(request.writer, "200 OK", style_css.content, "text/css")

    async def metrics(self, request):
        self.write_response(request.writer, "200 OK", self.metrics_provider.metrics(), "text/plain")

    def wifi(self):
        """The Wi-Fi signal (dBm, None while not connected)."""
        wlan = network.WLAN(network.STA_IF)
        try:
            rssi = wlan.status("rssi") if wlan.isconnected() else None
        except OSError:
            rssi = None
        return {"rssi": rssi}

    async def get_wifi(self, request):
        self.json_response(request.writer, "200 OK", self.wifi())

    async def get_firmware(self, request):
        self.json_response(request.writer, "200 OK", self.updater.state())

    async def get_input(self, request):
        self.json_response(request.writer, "200 OK", self.controller.state())

    async def events(self, request):
        """Server-sent events: what GET /api/input, /api/wifi and /api/firmware give, on every change of the input and every _EVENT_INTERVAL."""
        if self._event_streams >= self._MAX_EVENT_STREAMS:
            self.error(request.writer, "503 Service Unavailable", "Too many open pages")
            return
        self._event_streams += 1
        writer = request.writer
        try:
            writer.write("HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nCache-Control: no-cache\r\nConnection: close\r\n\r\n")
            while True:
                changed = self.controller.changed  # Before sending the state, not to miss a change in between
                state = {"input": self.controller.state(), "wifi": self.wifi(), "firmware": self.updater.state()}
                writer.write(f"data: {json.dumps(state)}\n\n")
                await writer.drain()
                try:
                    await asyncio.wait_for(changed.wait(), self._EVENT_INTERVAL)
                except asyncio.TimeoutError:
                    pass
        except OSError:  # The page is gone
            pass
        finally:
            self._event_streams -= 1

    async def switch_input(self, request):
        try:
            await self.controller.set_active_input(request.argument)
        except Exception as e:
            self.error(request.writer, "500 Internal Server Error", str(e))
        else:
            await self.get_input(request)

    async def get_config(self, request):
        self.json_response(request.writer, "200 OK", Config.public())

    async def set_config(self, request):
        size = self.content_length(request)
        if size is None:
            return
        if size > self._MAX_CONFIG_SIZE:
            self.error(request.writer, "413 Content Too Large", f"At most {self._MAX_CONFIG_SIZE} bytes")
            return
        repository = Config.update_repository
        try:
            restart = Config.apply(json.loads(await request.reader.readexactly(size)))
        except ValueError as e:  # Invalid JSON too
            self.error(request.writer, "400 Bad Request", str(e))
            return
        if Config.update_repository != repository:  # The release found is another repository's
            self.updater.latest = None
        self.json_response(request.writer, "200 OK", {"message": "Saved, restarting" if restart else "Saved", "restart": restart})
        if restart:  # The Wi-Fi settings only apply at start-up
            asyncio.create_task(self.updater.restart())

    async def install_file(self, request):
        """Installs the application image (firmware-ota.bin) sent as the request's body."""
        size = self.content_length(request)
        if size is None:
            return
        if request.headers.get("expect", "").lower() == "100-continue":  # curl asks before sending a large body
            request.writer.write("HTTP/1.1 100 Continue\r\n\r\n")
            await request.writer.drain()
        await self.install_update(request.writer, lambda: self.updater.install(request.reader.read, size))

    async def check_for_update(self, request):
        """Looks up the latest release now, for GET /api/firmware to tell."""
        try:
            await self.updater.check(Config.update_repository)
        except Exception as e:
            self.error(request.writer, "502 Bad Gateway", str(e))
        else:
            request.writer.write("HTTP/1.1 204 No Content\r\nConnection: close\r\n\r\n")

    async def install_latest(self, request):
        """Downloads the latest release and installs it."""
        async def install():
            return await self.updater.install_release(await self.updater.check(Config.update_repository))

        await self.install_update(request.writer, install)

    async def install_update(self, writer, install):
        try:
            async with self.controller.lock:  # No switch while the flash is being written
                version = await install()
        except ValueError as e:
            self.error(writer, "400 Bad Request", str(e))
        except Exception as e:
            self.error(writer, "500 Internal Server Error", str(e))
        else:
            self.json_response(writer, "200 OK", {"message": f"Restarting into {version}", "version": version})
            asyncio.create_task(self.updater.restart())

    async def read_ddc(self, request):
        """What the DDC/CI monitor on HDMI port <hdmi> tells: its name, current input value, and the input values it lists.

        Each is null when the monitor does not tell it (or not reliably).
        """
        hdmi = int(request.argument)
        monitor = next((device for device in Config.devices if isinstance(device, DdcMonitor) and device.hdmi == hdmi), None)
        if monitor is None:  # Not configured yet. Otherwise not a second one, which would set the port's I2C controller up again
            monitor = DdcMonitor(hdmi, {"A": 0, "B": 0})
        result = {"name": None, "input": None, "inputs": None}
        async with self.controller.lock:  # Not while a switch drives the same lines
            try:
                result["name"] = monitor.read_name()
            except OSError:
                pass
            try:
                result["input"] = await monitor.get_input()
            except OSError:
                pass
            try:
                result["inputs"] = await monitor.get_inputs()
            except OSError:
                pass
        self.json_response(request.writer, "200 OK", result)
