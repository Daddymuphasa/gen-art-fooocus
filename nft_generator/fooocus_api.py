"""
fooocus_api.py — Connects to the local Fooocus instance via its Gradio API
to submit image generation requests and retrieve results.
"""

import requests
import base64
import time
import json
import os
from pathlib import Path


class FooocusAPI:
    """Client for Fooocus local Gradio API."""

    def __init__(self, base_url: str = "http://localhost:7865"):
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()

    def is_running(self) -> bool:
        """Check if Fooocus is currently running and reachable."""
        try:
            r = self.session.get(f"{self.base_url}/", timeout=5)
            return r.status_code == 200
        except Exception:
            return False

    def wait_for_startup(self, timeout: int = 120, poll_interval: int = 3) -> bool:
        """Wait until Fooocus is ready (useful right after launch)."""
        print(f"  Waiting for Fooocus at {self.base_url} ...")
        start = time.time()
        while time.time() - start < timeout:
            if self.is_running():
                print("  Fooocus is ready!")
                return True
            time.sleep(poll_interval)
        print("  ERROR: Fooocus did not start within timeout.")
        return False

    def generate_image(
        self,
        prompt: str,
        negative_prompt: str = "",
        width: int = 1024,
        height: int = 1024,
        num_images: int = 1,
        seed: int = -1,
        style_selections: list = None,
        performance: str = "Speed",
        output_path: str = None,
    ) -> list[str]:
        """
        Generate image(s) via Fooocus Gradio API.
        Returns list of file paths to saved images.
        """
        if style_selections is None:
            style_selections = ["Fooocus V2", "Fooocus Enhance", "Fooocus Sharp"]

        # Fooocus Gradio API endpoint
        api_url = f"{self.base_url}/run/predict"

        # Build the payload matching Fooocus's Gradio interface
        payload = {
            "fn_index": 2,  # text2img function index
            "data": [
                prompt,            # positive prompt
                negative_prompt,   # negative prompt
                style_selections,  # styles
                performance,       # performance (Quality / Speed / Extreme Speed)
                f"{width}×{height}",  # aspect ratio
                num_images,        # image number
                "png",             # output format
                seed,              # seed (-1 = random)
                True,              # read wildcards in order
                2,                 # image sharpness
                7.0,               # guidance scale
                "dpmpp_2m_sde_gpu", # sampler
                "karras",          # scheduler
                30,                # steps
                1.0,               # base model weight
                False,             # refiner swap at step
                0.5,               # refiner switch step
                False,             # image prompt
                None, None, None, None,  # image prompt images
                0.5, 0.6,          # image prompt strengths
                "ImagePrompt",     # image prompt type
                False, None, 0.5, 0.6, "ImagePrompt",
                False, None, 0.5, 0.6, "ImagePrompt",
                False, None, 0.5, 0.6, "ImagePrompt",
            ],
            "session_hash": f"nft_gen_{int(time.time())}",
        }

        try:
            response = self.session.post(api_url, json=payload, timeout=300)
            response.raise_for_status()
            result = response.json()

            saved_paths = []
            if output_path and "data" in result:
                for i, img_data in enumerate(result["data"]):
                    if isinstance(img_data, list):
                        for j, img in enumerate(img_data):
                            path = self._save_image(img, output_path)
                            if path:
                                saved_paths.append(path)
                    elif isinstance(img_data, dict) and "name" in img_data:
                        # Gradio file reference
                        file_path = self._download_gradio_file(img_data["name"], output_path)
                        if file_path:
                            saved_paths.append(file_path)

            return saved_paths

        except requests.exceptions.ConnectionError:
            raise ConnectionError(
                f"Cannot connect to Fooocus at {self.base_url}.\n"
                "Make sure Fooocus is running (run run_fooocus.bat)."
            )
        except Exception as e:
            raise RuntimeError(f"Image generation failed: {e}")

    def _save_image(self, image_data, output_path: str) -> str | None:
        """Save a base64 image or file path to disk."""
        try:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            if isinstance(image_data, str) and image_data.startswith("data:image"):
                header, data = image_data.split(",", 1)
                img_bytes = base64.b64decode(data)
                with open(output_path, "wb") as f:
                    f.write(img_bytes)
                return output_path
            elif isinstance(image_data, str) and os.path.exists(image_data):
                import shutil
                shutil.copy(image_data, output_path)
                return output_path
        except Exception as e:
            print(f"  Warning: Could not save image: {e}")
        return None

    def _download_gradio_file(self, file_name: str, output_path: str) -> str | None:
        """Download a file from Gradio's temp file server."""
        try:
            url = f"{self.base_url}/file={file_name}"
            r = self.session.get(url, timeout=60)
            r.raise_for_status()
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            with open(output_path, "wb") as f:
                f.write(r.content)
            return output_path
        except Exception as e:
            print(f"  Warning: Could not download file {file_name}: {e}")
        return None
