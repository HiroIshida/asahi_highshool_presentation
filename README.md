# Robotics Presentation

Slides for a high school talk on robotics and AI.

[Download slides](https://github.com/HiroIshida/asahi_highshool_presentation/actions/workflows/build-slides.yml): sign in to GitHub, open the latest successful run, and select **slides-html** under **Artifacts**.

Unzip the download and open **slides.html** in your browser. If embedded videos do not play, use the YouTube links below them.

## Run locally

Requires Node.js 24 and Google Chrome.

```bash
./run.sh
```

This opens the slides at http://localhost:3030/. Press `Ctrl+C` to stop. To use another port, run `PORT=3040 ./run.sh`.

## View slides running on koishikawa

Requires SSH access via `ssh koishikawa`, curl, Firefox, and a slide server already running on port 3030 of koishikawa. Run this on your own computer:

```bash
./scripts/koishikawa-slides.sh          # Connect and open Firefox
./scripts/koishikawa-slides.sh start    # Connect without opening a browser
./scripts/koishikawa-slides.sh status   # Check the tunnel
./scripts/koishikawa-slides.sh stop     # Disconnect
```

The slides open at http://127.0.0.1:3030/ through an SSH tunnel. Repeated runs reuse the connection; the tunnel stays active after closing Firefox. Keep local port 3030 free before connecting.
