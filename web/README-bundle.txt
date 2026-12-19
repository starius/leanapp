Lean Offline — desktop browser edition

From this directory run:
  python3 serve.py .
Then open http://localhost:8000/ in a recent desktop Chromium browser.
An ordinary static HTTP server also works. Opening index.html directly as a
file:// URL does not work because browsers restrict workers there.

Lean runs entirely inside the browser using WebAssembly. The HTTP server only
serves these files; it does not run Lean or contact a proof-checking backend.
Keep the complete directory, including engine/, packs/ and content/.
The first proof check loads the engine and caches required libraries in browser
storage. Later checks reuse this disk cache. Lean still uses several GB of RAM;
use a normal browser window with enough free disk space for the library cache.

Progress is stored in this browser for this hostname and port. Use the app's
export function to keep a backup. Clearing site data deletes local progress and
the library cache. The cache is recreated from the bundled files when needed.

Sources, build instructions and license information:
https://github.com/starius/leanapp
See notices.txt for bundled license texts. This port is experimental; broad
proof-checking parity across the complete game catalog is not yet verified.
