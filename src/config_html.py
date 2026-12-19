# The configuration page, at /config (password-protected)
content = r"""<!DOCTYPE html>
<html lang="en">

<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>picoKVM settings</title>
    <link rel="stylesheet" href="/style.css">
    <style>
        main {
            max-width: 640px;
            margin: 0 auto;
            padding: 16px;
        }

        h1 {
            font-size: 22px;
        }

        section {
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 4px 16px 16px;
            margin-bottom: 16px;
        }

        h2 {
            font-size: 17px;
        }

        label {
            display: block;
            margin-top: 10px;
            font-size: 14px;
        }

        input:not([type=checkbox]):not([type=color]):not([type=range]),
        select,
        textarea {
            display: block;
            box-sizing: border-box;
            width: 100%;
            margin-top: 4px;
            padding: 7px;
            border: 1px solid var(--border);
            border-radius: 5px;
            background: var(--background);
            color: var(--text);
            font: inherit;
        }

        input[type=range] {
            display: block;
            width: 100%;
            margin: 8px 0 0;
        }

        textarea {
            font-family: monospace;
            min-height: 140px;
        }

        .row {
            display: flex;
            gap: 12px;
            align-items: flex-end;
        }

        .row>* {
            flex: 1;
        }

        .row>input[type=color] {
            flex: 0 0 48px;
            height: 36px;
            padding: 2px;
        }

        .subsection {
            border-top: 1px solid var(--border);
            margin-top: 14px;
            padding-top: 4px;
        }

        .monitor {
            margin-bottom: 12px;
            padding: 2px 12px 12px;
            border: 1px solid var(--border);
            border-radius: 6px;
            background: var(--background);
        }

        .monitor .status {
            background: var(--surface);
        }

        [hidden] {
            display: none !important; /* Over the display of the inputs */
        }

        h3 {
            font-size: 15px;
        }

        .head {
            display: flex;
            justify-content: space-between;
            align-items: baseline;
        }

        .status {
            display: flex;
            align-items: baseline;
            gap: 6px;
            margin-top: 10px;
            padding: 8px 10px;
            border: 1px solid var(--border);
            border-radius: 5px;
            background: var(--background);
            font-size: 14px;
        }

        /* A section's status, right of its title */
        .head-status {
            display: flex;
            flex-wrap: wrap;
            justify-content: flex-end;
            align-items: baseline;
            gap: 6px 8px;
        }

        button.icon {
            align-self: center;
            display: flex;
        }

        .status button.link {
            margin-left: auto;
        }

        .dot {
            flex: none;
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: var(--border);
        }

        .dot.on {
            background: var(--ok);
        }

        .dot.warn {
            background: var(--warn);
        }

        .dot.off {
            background: var(--error);
        }

        button.link {
            margin: 0;
            padding: 0;
            border: none;
            background: none;
            color: var(--accent);
            font-size: 14px;
            text-decoration: underline;
        }

        button {
            margin-top: 12px;
            padding: 8px 14px;
            border: 1px solid var(--border);
            border-radius: 5px;
            background: var(--background);
            color: var(--text);
            font: inherit;
            cursor: pointer;
        }

        button.primary {
            background: var(--accent);
            border-color: var(--accent);
            color: white;
        }

        button:disabled {
            opacity: 0.6;
            cursor: default;
        }

        progress {
            width: 100%;
        }

        footer {
            position: sticky;
            bottom: 0;
            padding: 8px 0 12px;
            background: var(--background);
        }
    </style>
</head>

<body>
    <main>
        <p><a href="/">&larr; Back</a></p>
        <h1>Settings</h1>

        <section id="firmware">
            <div class="head">
                <h2>Firmware</h2>
                <span class="head-status muted"><span id="update-dot" class="dot"></span><span id="update-text">Loading...</span><span id="update-to" hidden>&rarr; <a id="update-notes" target="_blank" rel="noopener" title="Release notes"></a></span><button id="update-install" class="link icon" hidden onclick="installLatest()"><svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M8 2v8M4.5 6.5 8 10l3.5-3.5M2 14h12"/></svg></button><button id="update-check" class="link icon" title="Check for updates" aria-label="Check for updates" onclick="checkUpdate()"><svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M13.5 8A5.5 5.5 0 1 1 11.9 4.1M13.5 1.5v3h-3"/></svg></button></span>
            </div>
            <label>Update repository (GitHub)
                <input id="update_repository" placeholder="owner/name">
            </label>
            <label><input id="auto_update" type="checkbox"> Install new releases automatically</label>
            <div class="subsection">
                <h3>Manual update</h3>
                <label>Firmware file (firmware-ota.bin)
                    <input id="file" type="file" accept=".bin">
                </label>
                <button onclick="upload()">Upload</button>
                <progress id="progress" max="1" value="0" hidden></progress>
                <div id="upload-message" class="muted"></div>
            </div>
        </section>

        <section>
            <div class="head">
                <h2>Wi-Fi</h2>
                <span class="head-status muted" title="Read every 5 seconds: move the device or its antenna and watch it"><span id="signal" class="signal"><span></span><span></span><span></span><span></span></span><span id="wifi-status"></span></span>
            </div>
            <p class="muted">Changing these restarts the device. If it cannot join the network any more, set them again over USB.</p>
            <label>Network (SSID) <input id="ssid"></label>
            <label>Password <input id="wifi_password" type="password" placeholder="Unchanged"></label>
            <label>Hostname <input id="hostname"></label>
        </section>

        <section>
            <h2>Inputs</h2>
            <div class="row">
                <label>Input A name <input id="name_A"></label>
                <input id="color_A" type="color" title="Input A color">
            </div>
            <div class="row">
                <label>Input B name <input id="name_B"></label>
                <input id="color_B" type="color" title="Input B color">
            </div>
            <label>LED brightness when idle: <span id="brightness_value"></span>
                <input id="brightness" type="range" min="0" max="1" step="0.05" oninput="showBrightness()">
            </label>
        </section>

        <section>
            <h2>Devices</h2>
            <div id="devices"></div>
            <button onclick="addDdc()">+ Add a DDC/CI monitor</button>
            <button onclick="addOther()">+ Add another device (JSON)</button>
        </section>

        <section>
            <h2>Admin password</h2>
            <label>New password <input id="admin_password" type="password" placeholder="Unchanged" autocomplete="new-password"></label>
            <label>Confirm <input id="admin_password_confirm" type="password" autocomplete="new-password"></label>
            <button id="clear_password" hidden onclick="passwordCleared = !passwordCleared; showPassword()"></button>
        </section>

        <footer>
            <button id="save" class="primary" onclick="save()">Save</button>
            <span id="save-message" class="muted"></span>
        </footer>
    </main>

    <script>
        const $ = id => document.getElementById(id);
        let devices = []; // {type, data}: data keeps the settings the form does not show
        let passwordSet = false, passwordCleared = false; // Cleared: to be removed by the next save

        // Lights the bars of a .signal for a Wi-Fi signal in dBm (null: not connected); returns it in words
        function showSignal(element, rssi) {
            const level = rssi === null || rssi === undefined ? 0 : rssi >= -55 ? 4 : rssi >= -67 ? 3 : rssi >= -75 ? 2 : 1;
            const words = ['not connected', 'weak', 'fair', 'good', 'excellent'][level];
            element.className = 'signal ' + (level ? words : '');
            element.querySelectorAll('span').forEach((bar, index) => bar.classList.toggle('on', index < level));
            return level ? rssi + ' dBm (' + words + ')' : words;
        }

        function showBrightness() {
            $('brightness_value').innerText = Math.round($('brightness').value * 100) + '%';
        }

        function field(label, input) {
            const element = document.createElement('label');
            element.append(label, input);
            return element;
        }

        function numberInput(value, onchange) {
            const input = document.createElement('input');
            input.type = 'number';
            input.min = 0;
            input.max = 255;
            input.value = value;
            input.onchange = () => onchange(parseInt(input.value));
            return input;
        }

        // VCP 0x60 values, as MCCS names them: monitors give the values, not the names
        const inputNames = { 1: 'VGA 1', 2: 'VGA 2', 3: 'DVI 1', 4: 'DVI 2', 5: 'Composite 1', 6: 'Composite 2', 7: 'S-Video 1', 8: 'S-Video 2', 9: 'Tuner 1', 10: 'Tuner 2', 11: 'Tuner 3', 12: 'Component 1', 13: 'Component 2', 14: 'Component 3', 15: 'DisplayPort 1', 16: 'DisplayPort 2', 17: 'HDMI 1', 18: 'HDMI 2' };
        const commonInputs = [15, 16, 17, 18, 3, 1]; // When the monitor does not list its own
        const readings = {}; // HDMI port -> what its monitor tells (GET /api/ddc), or the read in progress

        function inputName(value) {
            return (inputNames[value] || 'Other input') + ' (' + value + ')';
        }

        function readMonitor(hdmi, refresh) {
            if (!refresh && readings[hdmi])
                return readings[hdmi];
            const read = fetch('/api/ddc/' + hdmi).then(async response => {
                const result = await response.json();
                if (!response.ok)
                    throw new Error(result.message);
                return result;
            }).catch(error => ({ error: error.message })).then(result => {
                if (readings[hdmi] === read) // Not an older read, finishing after a refresh
                    readings[hdmi] = result;
            });
            return readings[hdmi] = read;
        }

        // The name and current input of the monitor on the port: dot color, text
        function monitorStatus(hdmi, reading) {
            if (!reading || reading instanceof Promise)
                return ['', 'Reading the monitor...'];
            if (reading.error)
                return ['off', 'Could not read the monitor: ' + reading.error];
            const name = reading.name || 'A monitor';
            if (reading.input !== null)
                return ['on', name + ', now on ' + inputName(reading.input)];
            if (reading.name)
                return ['warn', name + ' found, but it does not tell its input: enable DDC/CI in its menu'];
            return ['off', 'No monitor answers on HDMI ' + hdmi + ': check the cable'];
        }

        // A list of the monitor's inputs (or the common ones), then Other value... for a number
        function inputField(data, input, reading) {
            const listed = reading && reading.inputs ? reading.inputs : commonInputs;
            const values = [...new Set([...listed, data.inputs.A, data.inputs.B])];
            const select = document.createElement('select');
            for (const value of values)
                select.append(new Option(inputName(value), value, false, value === data.inputs[input]));
            select.append(new Option('Other value...', ''));
            const other = numberInput(data.inputs[input], value => data.inputs[input] = value);
            other.hidden = true;
            select.onchange = () => {
                other.hidden = select.value !== '';
                if (select.value !== '')
                    data.inputs[input] = parseInt(select.value);
                else
                    other.focus();
            };
            const label = field($('name_' + input).value, select);
            label.append(other);
            return label;
        }

        function renderDdc(box, data) {
            const reading = readings[data.hdmi];
            const port = document.createElement('select');
            for (const hdmi of [1, 2])
                port.append(new Option('HDMI ' + hdmi, hdmi, false, data.hdmi === hdmi));
            port.onchange = () => {
                data.hdmi = parseInt(port.value);
                renderDevices();
            };
            box.append(field('Port', port));
            const [state, text] = monitorStatus(data.hdmi, reading);
            const status = document.createElement('div');
            status.className = 'status';
            status.append(Object.assign(document.createElement('span'), { className: 'dot ' + state }), text);
            const refresh = Object.assign(document.createElement('button'), { className: 'link icon', innerHTML: $('update-check').innerHTML, title: 'Read the monitor again' });
            refresh.ariaLabel = refresh.title;
            refresh.onclick = () => {
                readMonitor(data.hdmi, true).then(renderDevices);
                renderDevices();
            };
            status.append(refresh);
            box.append(status);
            const values = document.createElement('div');
            values.className = 'row';
            for (const input of ['A', 'B'])
                values.append(inputField(data, input, reading));
            box.append(values);
            const powerOn = document.createElement('input');
            powerOn.type = 'checkbox';
            powerOn.checked = !!data.power_on;
            powerOn.onchange = () => data.power_on = powerOn.checked;
            box.append(field(powerOn, ' Power the monitor on first'));
            if (!reading)
                readMonitor(data.hdmi).then(renderDevices);
        }

        function renderDevices() {
            const container = $('devices');
            container.replaceChildren();
            if (!devices.length)
                container.append(Object.assign(document.createElement('p'), { className: 'muted', innerText: 'None: only the USB peripherals switch.' }));
            devices.forEach((monitor, index) => {
                const box = document.createElement('div');
                box.className = 'monitor';
                const head = document.createElement('div');
                head.className = 'head';
                const title = document.createElement('h3');
                title.innerText = monitor.type === 'DdcMonitor' ? 'DDC/CI monitor' : monitor.type;
                const remove = Object.assign(document.createElement('button'), { className: 'link', innerText: 'Remove' });
                remove.onclick = () => {
                    devices.splice(index, 1);
                    renderDevices();
                };
                head.append(title, remove);
                box.append(head);
                if (monitor.type === 'DdcMonitor')
                    renderDdc(box, monitor.data);
                else {
                    const text = document.createElement('textarea');
                    text.value = JSON.stringify(monitor, null, 2);
                    text.onchange = () => {
                        try {
                            Object.assign(monitor, JSON.parse(text.value));
                            text.setCustomValidity('');
                        } catch (e) {
                            text.setCustomValidity('Invalid JSON');
                            text.reportValidity();
                        }
                    };
                    box.append(text);
                }
                container.append(box);
            });
        }

        function addDdc() {
            const used = devices.filter(monitor => monitor.type === 'DdcMonitor').map(monitor => monitor.data.hdmi);
            devices.push({ type: 'DdcMonitor', data: { hdmi: used.includes(1) ? 2 : 1, inputs: { A: 15, B: 17 }, power_on: false } });
            renderDevices();
        }

        function addOther() {
            devices.push({ type: 'GenericDevice', data: { uri: 'http://monitor/api', method: 'POST', kwargs: { A: { data: '' }, B: { data: '' } } } });
            renderDevices();
        }

        async function load() {
            const response = await fetch('/api/config');
            const settings = await response.json();
            if (!response.ok) {
                $('save-message').innerText = settings.message;
                $('save').disabled = true;
                return;
            }
            $('ssid').value = settings.wireless_network.SSID;
            $('hostname').value = settings.wireless_network.hostname;
            for (const input of ['A', 'B']) {
                $('name_' + input).value = settings.inputs[input].name;
                $('color_' + input).value = settings.inputs[input].color.toLowerCase();
            }
            $('brightness').value = settings.led_idle_brightness;
            showBrightness();
            $('update_repository').value = repository = settings.update_repository;
            $('update-notes').href = 'https://github.com/' + repository + '/releases/tag/' + available; // If shown before the settings came
            $('auto_update').checked = settings.auto_update;
            devices = settings.devices;
            renderDevices();
            passwordSet = settings.admin_password_set;
            showPassword();
        }

        function showPassword() {
            $('clear_password').hidden = !passwordSet;
            $('clear_password').innerText = passwordCleared ? 'Keep password' : 'Clear password';
            $('admin_password').placeholder = passwordCleared ? 'Cleared' : 'Unchanged';
            $('admin_password').disabled = $('admin_password_confirm').disabled = passwordCleared;
            if (passwordCleared)
                $('admin_password').value = $('admin_password_confirm').value = '';
        }

        async function save() {
            const message = $('save-message');
            if ($('admin_password').value !== $('admin_password_confirm').value) {
                message.innerText = 'The admin passwords differ';
                return;
            }
            const settings = {
                wireless_network: { SSID: $('ssid').value, hostname: $('hostname').value, password: $('wifi_password').value },
                inputs: {
                    A: { name: $('name_A').value, color: $('color_A').value },
                    B: { name: $('name_B').value, color: $('color_B').value },
                },
                led_idle_brightness: parseFloat($('brightness').value),
                update_repository: $('update_repository').value,
                auto_update: $('auto_update').checked,
                admin_password: passwordCleared ? null : $('admin_password').value,
                devices,
            };
            $('save').disabled = true;
            message.innerText = 'Saving...';
            try {
                const response = await fetch('/api/config', { method: 'POST', body: JSON.stringify(settings) });
                const data = await response.json();
                message.innerText = data.message;
                if (response.ok && data.restart) {
                    const host = settings.wireless_network.hostname;
                    message.innerText = 'Saved. Restarting: the device will be back at http://' + host + '.local';
                    return;
                }
                if (response.ok) {
                    repository = settings.update_repository;
                    showStatus(true); // A new repository forgets the release found in the previous one
                    passwordSet = !passwordCleared && (passwordSet || !!$('admin_password').value);
                    passwordCleared = false;
                    $('wifi_password').value = $('admin_password').value = $('admin_password_confirm').value = '';
                    showPassword();
                    renderDevices(); // The input names in the monitors' labels
                }
            } catch (e) {
                message.innerText = 'Not saved: ' + e.message;
            }
            $('save').disabled = false;
        }

        let available = null; // The newer release to install, if any
        let repository = ''; // Where it comes from, as saved
        let running = ''; // The firmware version

        // The firmware status, right of the section title: dot color, text; no links while busy
        function showUpdate(state, text, busy) {
            $('update-dot').className = 'dot ' + state;
            $('update-text').innerText = text;
            $('update-to').hidden = $('update-install').hidden = busy || !available;
            $('update-notes').innerText = available;
            $('update-install').title = $('update-install').ariaLabel = 'Install ' + available;
            $('update-notes').href = 'https://github.com/' + repository + '/releases/tag/' + available;
            $('update-check').hidden = !!busy;
        }

        function showAvailable(version, latest) {
            running = version;
            available = latest;
            showUpdate(latest ? 'warn' : '', version);
        }

        // What the device tells (GET /api/status): the Wi-Fi signal, and with firmware, the firmware row. Throws while it does not answer.
        async function showStatus(firmware) {
            let data;
            try {
                const response = await fetch('/api/status', { signal: AbortSignal.timeout(3000) }); // The device may be restarting
                data = await response.json();
            } catch (e) {
                showSignal($('signal'), null);
                $('wifi-status').innerText = 'The device does not answer';
                throw e;
            }
            $('wifi-status').innerText = showSignal($('signal'), data.rssi);
            if (firmware) {
                if (data.last_update) // How the last update went, on mouseover
                    $('update-text').title = data.last_update;
                showAvailable(data.version, data.update); // A newer release, found by the daily check
            }
        }

        async function checkUpdate() {
            showUpdate('', 'Checking for updates...', true);
            try {
                const response = await fetch('/api/update/latest');
                const data = await response.json();
                if (!response.ok)
                    throw new Error(data.message);
                if (data.newer)
                    showAvailable(running, data.version);
                else {
                    available = null;
                    showUpdate('on', running + ', up to date');
                }
            } catch (e) {
                showUpdate('off', 'Check failed: ' + e.message);
            }
        }

        // After an update: the device restarts into it, then confirms it once back on the network. True once back.
        async function waitForRestart(say) {
            say('Restarting...');
            await new Promise(resolve => setTimeout(resolve, 5000));
            for (let attempt = 0; attempt < 60; attempt++) {
                try {
                    await showStatus(true);
                    return true;
                } catch (e) {
                    await new Promise(resolve => setTimeout(resolve, 3000));
                }
            }
            say('The device did not come back: check it over USB');
            return false;
        }

        async function installLatest() {
            if (!confirm('Install ' + available + '? The device restarts into it.'))
                return;
            showUpdate('', 'Installing ' + available + ' (about a minute)...', true);
            try {
                const response = await fetch('/api/update/latest', { method: 'POST' });
                const data = await response.json();
                if (!response.ok)
                    throw new Error(data.message);
                await waitForRestart(text => showUpdate('', text, true));
            } catch (e) {
                showUpdate('off', 'Update failed: ' + e.message);
            }
        }

        function upload() {
            const file = $('file').files[0];
            if (!file) {
                $('upload-message').innerText = 'Choose firmware-ota.bin first';
                return;
            }
            const request = new XMLHttpRequest(); // Unlike fetch, it reports the upload's progress
            request.open('POST', '/api/update');
            request.upload.onprogress = event => $('progress').value = event.loaded / event.total;
            request.onload = async () => {
                $('progress').hidden = true;
                const data = JSON.parse(request.responseText);
                if (request.status !== 200)
                    $('upload-message').innerText = 'Update failed: ' + data.message;
                else if (await waitForRestart(text => $('upload-message').innerText = text))
                    $('upload-message').innerText = '';
            };
            request.onerror = () => {
                $('progress').hidden = true;
                $('upload-message').innerText = 'Upload failed';
            };
            $('progress').hidden = false;
            $('upload-message').innerText = 'Uploading ' + file.name + '...';
            request.send(file);
        }

        window.onload = () => {
            load();
            showStatus(true).catch(() => {});
            setInterval(() => {
                if (!document.hidden)
                    showStatus(false).catch(() => {}); // The signal, for placing the device
            }, 5000);
        };
    </script>
</body>

</html>"""
