"""
generator.py — Core batch NFT generation engine.
Orchestrates trait picking, prompt building, image generation, and metadata export.
"""

import os
import json
import time
import random
import threading
from pathlib import Path
from datetime import datetime

from traits import TraitSystem
from metadata import MetadataBuilder
from fooocus_api import FooocusAPI


class NFTGenerator:
    """
    Batch NFT collection generator.
    Connects to local Fooocus instance to generate images
    and exports ERC-721 compatible metadata.
    """

    def __init__(self, config_path: str = "config.json"):
        with open(config_path, "r", encoding="utf-8") as f:
            self.config = json.load(f)

        self.collection_name = self.config.get("collection_name", "NFT Collection")
        self.total_supply = self.config.get("total_supply", 10)
        self.fooocus_url = self.config.get("fooocus_api_url", "http://localhost:7865")
        self.base_output_dir = self.config.get("output_dir", "collections")

        # Build run-specific output dir (timestamped)
        safe_name = "".join(c if c.isalnum() or c in " _-" else "_" for c in self.collection_name)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.output_dir = os.path.join(self.base_output_dir, f"{safe_name}_{timestamp}")
        os.makedirs(os.path.join(self.output_dir, "images"), exist_ok=True)
        os.makedirs(os.path.join(self.output_dir, "metadata"), exist_ok=True)

        self.trait_system = TraitSystem(self.config)
        self.metadata_builder = MetadataBuilder(self.config, self.output_dir)
        self.fooocus = FooocusAPI(self.fooocus_url)

        # Progress tracking
        self.progress = {
            "total": 0,
            "completed": 0,
            "failed": 0,
            "status": "idle",
            "current_token": None,
            "log": [],
        }
        self._stop_event = threading.Event()

    def log(self, msg: str):
        timestamp = datetime.now().strftime("%H:%M:%S")
        entry = f"[{timestamp}] {msg}"
        print(entry)
        self.progress["log"].append(entry)
        # Keep log manageable
        if len(self.progress["log"]) > 500:
            self.progress["log"] = self.progress["log"][-500:]

    def generate_collection(
        self,
        count: int = None,
        start_token_id: int = 1,
        on_progress=None,
    ) -> dict:
        """
        Generate a full NFT collection.

        Args:
            count: Number of NFTs to generate (defaults to total_supply from config)
            start_token_id: Starting token ID (default 1)
            on_progress: Optional callback(progress_dict) called after each NFT

        Returns:
            Summary dict with stats and output paths
        """
        count = count or self.total_supply
        self.progress["total"] = count
        self.progress["completed"] = 0
        self.progress["failed"] = 0
        self.progress["status"] = "running"
        self._stop_event.clear()

        self.log(f"Starting collection: '{self.collection_name}'")
        self.log(f"Generating {count} unique NFTs...")
        self.log(f"Output directory: {self.output_dir}")
        self.log("─" * 50)

        # Check Fooocus is running
        if not self.fooocus.is_running():
            self.progress["status"] = "error"
            self.log("ERROR: Fooocus is not running!")
            self.log("Please start Fooocus first using run_fooocus.bat")
            raise ConnectionError("Fooocus is not running at " + self.fooocus_url)

        self.log("Fooocus is online ✓")
        self.log("─" * 50)

        # Generate all unique trait combos first
        self.log(f"Generating {count} unique trait combinations...")
        combinations = self.trait_system.generate_unique_combinations(count)
        self.log(f"Generated {len(combinations)} unique combinations ✓")
        self.log("─" * 50)

        all_token_metadata = []
        failed_tokens = []

        for i, combo in enumerate(combinations):
            if self._stop_event.is_set():
                self.log("Generation stopped by user.")
                break

            token_id = start_token_id + i
            self.progress["current_token"] = token_id
            self.log(f"[{i+1}/{len(combinations)}] Generating NFT #{token_id}...")

            try:
                # Build prompt from traits
                prompt = self.trait_system.build_prompt(combo, self.config)
                negative_prompt = self.config.get("negative_prompt", "")
                self.log(f"  Prompt: {prompt[:100]}...")

                # Log traits
                trait_summary = " | ".join(
                    f"{k}: {v['name']}"
                    for k, v in combo.items()
                    if not k.startswith("_")
                )
                self.log(f"  Traits: {trait_summary}")

                # Calculate rarity
                rarity_score = self.trait_system.calculate_rarity_score(combo)
                rarity_tier = self.trait_system.get_rarity_tier(rarity_score)
                self.log(f"  Rarity: {rarity_tier} ({rarity_score}/100)")

                # Generate image path
                image_filename = f"{token_id}.png"
                image_path = os.path.join(self.output_dir, "images", image_filename)

                # Generate image via Fooocus
                width = self.config.get("image_width", 1024)
                height = self.config.get("image_height", 1024)
                seed = combo.get("_seed", random.randint(0, 2**32 - 1))

                saved_paths = self.fooocus.generate_image(
                    prompt=prompt,
                    negative_prompt=negative_prompt,
                    width=width,
                    height=height,
                    num_images=1,
                    seed=seed,
                    output_path=image_path,
                )

                if not saved_paths:
                    raise RuntimeError("No image was returned by Fooocus")

                self.log(f"  Image saved → {image_filename} ✓")

                # Build and save metadata
                token_metadata = self.metadata_builder.build_token_metadata(
                    token_id=token_id,
                    combo=combo,
                    rarity_score=rarity_score,
                    rarity_tier=rarity_tier,
                    image_filename=image_filename,
                )
                self.metadata_builder.save_token_metadata(token_id, token_metadata)
                all_token_metadata.append(token_metadata)

                self.progress["completed"] += 1
                self.log(f"  NFT #{token_id} complete ✓")

            except Exception as e:
                self.progress["failed"] += 1
                failed_tokens.append(token_id)
                self.log(f"  ERROR generating NFT #{token_id}: {e}")

            if on_progress:
                on_progress(dict(self.progress))

            self.log("")

        # Save collection manifest
        self.log("─" * 50)
        self.log("Saving collection manifest...")
        self.metadata_builder.save_collection_manifest(all_token_metadata)

        # Summary
        summary = {
            "collection_name": self.collection_name,
            "total_generated": self.progress["completed"],
            "total_failed": self.progress["failed"],
            "output_dir": self.output_dir,
            "images_dir": os.path.join(self.output_dir, "images"),
            "metadata_dir": os.path.join(self.output_dir, "metadata"),
        }

        self.progress["status"] = "complete"
        self.log("─" * 50)
        self.log(f"COLLECTION COMPLETE!")
        self.log(f"  Generated: {summary['total_generated']} NFTs")
        self.log(f"  Failed:    {summary['total_failed']} NFTs")
        self.log(f"  Location:  {self.output_dir}")
        self.log("─" * 50)
        self.log("Next steps:")
        self.log("  1. Upload 'images/' folder to IPFS (Pinata, NFT.Storage, etc.)")
        self.log("  2. Update metadata files with IPFS image hashes")
        self.log("  3. Upload 'metadata/' folder to IPFS")
        self.log("  4. Deploy your ERC-721 contract with the metadata base URI")

        return summary

    def stop(self):
        """Signal the generator to stop after the current NFT."""
        self._stop_event.set()
        self.progress["status"] = "stopping"
        self.log("Stop signal sent. Will stop after current NFT...")
