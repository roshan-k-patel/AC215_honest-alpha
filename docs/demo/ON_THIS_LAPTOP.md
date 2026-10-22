# Presenting from Saul's laptop

1. Open Docker Desktop and wait until it is running. Connect to the internet.
2. Double-click **Demo.command** in the project folder. It starts the dedicated
   stack, preserves the database, and checks upload, stored runs and real retrieval.
3. Open **http://127.0.0.1:18767** in **Chrome Work**. Open the numbered links and
   select the sample upload files before presenting. Keep the launcher window open.
4. Follow the [three-minute script](DEMO_SCRIPT.md). The controls page has the
   exact query, code, slides and spoken backup video.

The same launch from Terminal, from any starting folder:

```sh
cd /Users/saulrichardson/projects/harvard/courses/advanced-practical-data-science/fall-2026/honest-alpha
./Demo.command
```

Allow a couple of minutes for startup and checks before the meeting. The launcher
uses the existing built images, Python 3, Docker and the approved private file at
`../secrets/honest-alpha.env`. It does not depend on Codex running or an API key
exported in the terminal. The private file is outside the project repository.
Do not open it during screen sharing.

For a **fresh real agent investigation**, run `./Demo.command agent` in a second
terminal in this folder. It writes and executes new analysis code and prints the
new run's URL. This calls the model API and may take several minutes. The prepared
57-second run is the main presentation path. The UI analysis button is disabled.

To repeat the startup checks without a links server: `./Demo.command check`.
To stop the links server, press Control-C in its terminal; the app and database
stay running. To bring everything back after closing Docker or restarting the
laptop, open Docker Desktop, then double-click Demo.command again.

App: port 18010; test service: 18011; database: 15433; controls: 18767.
The launcher uses only Compose project `honest-alpha-friday-rehearsal`.
Live upload and stored output work locally. Live retrieval and a fresh agent
need the internet and the existing API key. The saved benchmark verdict and
spoken backup are included locally; no DVC download is needed for this walkthrough.
