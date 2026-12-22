// Runs the ShipTrack Django API in a background thread (Pyodide).
import { loadPyodide } from "./pyodide.mjs";

const here = new URL("./", import.meta.url).href;
let handle;

const ready = (async () => {
  const archive = fetch(here + "app.zip").then((r) => {
    if (!r.ok) throw new Error("Could not download the API code");
    return r.arrayBuffer();
  });
  const py = await loadPyodide({ indexURL: here });
  postMessage({ progress: "Starting the Django API…" });
  py.unpackArchive(new Uint8Array(await archive), "zip", { extractDir: "/app" });
  py.runPython('import sys; sys.path.insert(0, "/app"); import shiptrack_demo');
  postMessage({ progress: "Creating the database and sample shipments…" });
  py.runPython("shiptrack_demo.start()");
  handle = py.runPython("shiptrack_demo.handle");
  postMessage({ ready: true });
})().catch((error) => postMessage({ failed: String(error?.message || error).slice(-400) }));

onmessage = async ({ data }) => {
  await ready;
  const { id, method, path, body, auth } = data;
  try {
    postMessage({ id, ...JSON.parse(handle(method, path, body, auth)) });
  } catch (error) {
    postMessage({ id, status: 500, body: JSON.stringify({ detail: "The demo API hit an error." }) });
  }
};
