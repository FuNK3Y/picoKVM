# The web page (frozen code cannot open files: it is a module rather than index.html)
content = r"""<!DOCTYPE html>
<html lang="en">

<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{hostname}}</title>
    <link rel="stylesheet" href="/style.css">
    <style>
        body {
            display: flex;
            justify-content: center;
            align-items: center;
            height: 100vh;
        }

        .button-container {
            text-align: center;
        }

        .settings {
            margin-top: 20px;
        }

        .corner {
            position: fixed;
            top: 12px;
            right: 16px;
            display: flex;
            align-items: flex-end;
            gap: 8px;
        }

        #update {
            display: flex;
            color: var(--accent);
        }

        .api-button.switching {
            animation: pulse 0.4s infinite alternate;
        }

        @keyframes pulse {
            to {
                opacity: 0.4;
            }
        }

        .api-button {
            padding: 20px 40px;
            font-size: 20px;
            cursor: pointer;
            border: none;
            background-color: var(--accent);
            color: white;
            border-radius: 5px;
        }
    </style>
    <script>
        function showInput(state) {
            const [input, settings] = Object.entries(state.switching || state.active_input)[0];
            const button = document.querySelector('.api-button');
            button.innerText = (state.switching ? 'Switching to ' : 'Active input: ') + settings.name;
            button.style.backgroundColor = settings.color;
            button.classList.toggle('switching', !!state.switching);
            document.querySelector('#error').innerText = state.error ? 'Switch failed: ' + state.error : '';
        }

        function showWifi(wifi) {
            const signal = document.querySelector('.corner .signal');
            signal.title = 'Wi-Fi signal: ' + showSignal(signal, wifi.rssi);
        }

        function showFirmware(firmware) {
            const update = document.querySelector('#update');
            update.hidden = !firmware.update_available;
            update.title = update.ariaLabel = 'Update ' + firmware.latest_release + ' available';
        }

        // Lights the bars of a .signal for a Wi-Fi signal in dBm (null: not connected); returns it in words
        function showSignal(element, rssi) {
            const level = rssi === null || rssi === undefined ? 0 : rssi >= -55 ? 4 : rssi >= -67 ? 3 : rssi >= -75 ? 2 : 1;
            const words = ['not connected', 'weak', 'fair', 'good', 'excellent'][level];
            element.className = 'signal ' + (level ? words : '');
            element.querySelectorAll('span').forEach((bar, index) => bar.classList.toggle('on', index < level));
            return level ? rssi + ' dBm (' + words + ')' : words;
        }

        // The state comes from the device as it changes, whoever switches (this page, another one, the button)
        function listen() {
            const events = new EventSource('/api/events');
            events.onmessage = event => {
                const data = JSON.parse(event.data);
                showInput(data.input);
                showWifi(data.wifi);
                showFirmware(data.firmware);
            };
            events.onerror = () => {
                document.querySelector('.api-button').innerText = 'Reconnecting...';
                if (events.readyState === EventSource.CLOSED) // Refused (too many open pages): the browser gives up
                    setTimeout(listen, 5000);
            };
        }

        async function toggle() {
            const response = await fetch('/api/input/switch', { method: 'POST' });
            const data = await response.json();
            if (response.ok)
                showInput(data);
            else
                document.querySelector('#error').innerText = 'Switch failed: ' + data.message;
        }

        window.onload = listen;
    </script>
</head>

<body>
    <div class="corner">
        <a id="update" href="/config#firmware" hidden><svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M8 2v8M4.5 6.5 8 10l3.5-3.5M2 14h12"/></svg></a>
        <span class="signal" title="Wi-Fi signal"><span></span><span></span><span></span><span></span></span>
    </div>
    <div class="button-container">
        <button class="api-button" onclick="toggle()">Loading...</button>
        <div id="error" class="error"></div>
        <div class="settings muted">
            <a href="/config">Settings</a>
        </div>
    </div>
</body>

</html>"""
