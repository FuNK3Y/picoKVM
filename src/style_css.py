# The stylesheet of the web pages, light or dark as the browser prefers
content = r""":root {
    color-scheme: light dark;
    --background: #ffffff;
    --surface: #f3f5f7;
    --text: #1d2125;
    --muted: #5f6b76;
    --border: #d5dbe1;
    --accent: #5f7c93;
    --error: #d12c0c;
    --ok: #2e8540;
    --warn: #c27c0e;
}

@media (prefers-color-scheme: dark) {
    :root {
        --background: #15181b;
        --surface: #1f2428;
        --text: #e4e8eb;
        --muted: #98a3ad;
        --border: #343b42;
        --accent: #92a5b4;
        --error: #ff6a4d;
        --ok: #5cc171;
        --warn: #f0b04a;
    }
}

body {
    margin: 0;
    background: var(--background);
    color: var(--text);
    font-family: Arial, sans-serif;
}

a {
    color: var(--accent);
}

[hidden] {
    display: none !important; /* Over any display set on the element */
}

.muted {
    color: var(--muted);
    font-size: 14px;
}

.error {
    color: var(--error);
}

/* Wi-Fi signal bars: showSignal() lights them, colored weak or fair below good */
.signal {
    display: inline-flex;
    align-items: flex-end;
    gap: 2px;
    height: 14px;
}

.signal span {
    width: 4px;
    border-radius: 1px;
    background: var(--border);
}

.signal span:nth-child(1) {
    height: 30%;
}

.signal span:nth-child(2) {
    height: 55%;
}

.signal span:nth-child(3) {
    height: 80%;
}

.signal span:nth-child(4) {
    height: 100%;
}

.signal span.on {
    background: var(--ok);
}

.signal.fair span.on {
    background: var(--warn);
}

.signal.weak span.on {
    background: var(--error);
}
"""
