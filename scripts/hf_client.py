import json
import os
import urllib.error
import urllib.request
import uuid

# ------------------------------------------------------------
# Configuration
# ------------------------------------------------------------

# Maximum time (seconds) for any network request
REQUEST_TIMEOUT = 120
FACADE_STREAM_TIMEOUT = 600

# Base URL for your Hugging Face Space
SPACE_BASE = "https://scarlettstudios-facademaker-inference.hf.space"

# ------------------------------------------------------------
# Public API (low-level helpers exported for use in utils.py)
# ------------------------------------------------------------


# ------------------------------------------------------------
# Gradio Function Resolution
# ------------------------------------------------------------


def _resolve_fn_index(api_name="predict"):
    """
    Fetch Space config and determine which fn_index
    corresponds to the provided api_name.
    """
    try:
        with urllib.request.urlopen(f"{SPACE_BASE}/config", timeout=REQUEST_TIMEOUT) as resp:
            config = json.loads(resp.read().decode())

    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP error fetching Space config: {e.code} {e.reason}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"Connection error fetching Space config: {e.reason}") from e
    except json.JSONDecodeError as e:
        raise RuntimeError("Invalid JSON received from Space config.") from e
    except TimeoutError as e:
        raise RuntimeError("Timeout fetching Space config.") from e

    dependencies = config.get("dependencies")
    if not dependencies:
        raise RuntimeError("Space config missing 'dependencies' field.")

    for i, dep in enumerate(dependencies):
        if dep.get("api_name") == api_name:
            return i

    raise RuntimeError(f"api_name '{api_name}' not found in Space config.")


# ------------------------------------------------------------
# File Upload
# ------------------------------------------------------------


def _upload_file(image_path, raw_bytes):
    """
    Upload image to Gradio Space file endpoint.
    Returns uploaded file path used in queue payload.
    """
    boundary = "----Boundary" + uuid.uuid4().hex
    filename = os.path.basename(image_path)

    body = (
        (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="files"; filename="{filename}"\r\n'
            f"Content-Type: image/png\r\n\r\n"
        ).encode()
        + raw_bytes
        + f"\r\n--{boundary}--\r\n".encode()
    )

    upload_req = urllib.request.Request(
        f"{SPACE_BASE}/gradio_api/upload",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(upload_req, timeout=REQUEST_TIMEOUT) as resp:
            upload_data = json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Upload HTTP error: {e.code} {e.reason}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"Upload connection error: {e.reason}") from e
    except json.JSONDecodeError as e:
        raise RuntimeError("Invalid JSON returned during upload.") from e
    except TimeoutError as e:
        raise RuntimeError("Upload request timed out.") from e

    if not upload_data:
        raise RuntimeError("Upload returned empty response.")

    return upload_data[0]


# ------------------------------------------------------------
# Queue Join
# ------------------------------------------------------------


def _join_queue(payload):
    """
    Submit payload to Gradio queue and return event_id.
    """
    join_req = urllib.request.Request(
        f"{SPACE_BASE}/gradio_api/queue/join",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(join_req, timeout=REQUEST_TIMEOUT) as resp:
            join_data = json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Queue join HTTP error: {e.code} {e.reason}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"Queue join connection error: {e.reason}") from e
    except json.JSONDecodeError as e:
        raise RuntimeError("Invalid JSON returned from queue join.") from e
    except TimeoutError as e:
        raise RuntimeError("Queue join timed out.") from e

    event_id = join_data.get("event_id")
    if not event_id:
        raise RuntimeError(f"Invalid queue response: {join_data}")

    return event_id


# ------------------------------------------------------------
# Queue Polling (SSE Stream)
# ------------------------------------------------------------


def _poll_queue(session_hash, *, timeout=REQUEST_TIMEOUT):
    """
    Poll the Gradio SSE queue until processing completes.
    Returns the result data list.
    """

    poll_url = f"{SPACE_BASE}/gradio_api/queue/data?session_hash={session_hash}"

    try:
        with urllib.request.urlopen(poll_url, timeout=timeout) as resp:
            for raw_line in resp:
                line = raw_line.decode().strip()

                # Only process SSE "data:" lines
                if not line.startswith("data:"):
                    continue

                json_str = line[5:].strip()
                if not json_str:
                    continue

                event = json.loads(json_str)

                # Processing completed successfully
                if event.get("msg") == "process_completed":
                    result_output = event.get("output")

                    if (
                        event.get("success", True)
                        and isinstance(result_output, dict)
                        and result_output.get("data")
                    ):
                        return result_output["data"]
                    else:
                        raise RuntimeError(f"Space error: {event}")

                # Processing failed
                if event.get("msg") == "process_failed":
                    raise RuntimeError(f"Space failed: {event}")

    except urllib.error.URLError as e:
        raise RuntimeError(f"Queue polling connection error: {e.reason}") from e
    except TimeoutError as e:
        raise RuntimeError("Queue polling timed out.") from e
    except json.JSONDecodeError as e:
        raise RuntimeError("Invalid JSON received while polling queue.") from e

    raise RuntimeError("No output received from Space.")


# ------------------------------------------------------------
# Download Generated Results
# ------------------------------------------------------------


def _download_results(output, textures_dir, timestamp, diffuse_path=None):
    """Download the response in API order and return Blender texture paths."""
    maps = ("depth", "normal", "roughness", "mask")
    names = maps if diffuse_path is not None else ("facade", *maps)
    if not isinstance(output, list) or len(output) != len(names):
        raise RuntimeError(f"Expected {len(names)} files from the Space.")

    try:
        urls = [item["url"] for item in output]
    except (KeyError, TypeError) as e:
        raise RuntimeError("Space response is missing a download URL.") from e

    textures = {}
    for name, url in zip(names, urls, strict=True):
        path = os.path.join(textures_dir, f"{name}_{timestamp}.png")
        textures["diffuse" if name == "facade" else name] = _download_file(url, path)
    if diffuse_path is not None:
        textures["diffuse"] = diffuse_path
    return textures


# ------------------------------------------------------------
# File Downloader Helper
# ------------------------------------------------------------


def _download_file(url, path):
    """
    Download file from URL and write to disk.
    Returns local file path.
    """
    try:
        with urllib.request.urlopen(url, timeout=REQUEST_TIMEOUT) as resp:
            data = resp.read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Download HTTP error: {e.code} {e.reason}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"Download connection error: {e.reason}") from e
    except TimeoutError as e:
        raise RuntimeError("Download timed out.") from e

    try:
        with open(path, "wb") as f:
            f.write(data)
    except OSError as e:
        raise RuntimeError(f"Failed to write file {path}: {e}") from e

    return path
