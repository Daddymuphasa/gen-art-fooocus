"""
metadata.py — ERC-721 / OpenSea standard metadata builder.
Generates JSON metadata files for each NFT in the collection.
"""

import json
import os
from datetime import datetime


class MetadataBuilder:
    """Builds ERC-721 compatible NFT metadata JSON files."""

    def __init__(self, config: dict, output_dir: str):
        self.config = config
        self.output_dir = output_dir
        self.collection_name = config.get("collection_name", "NFT Collection")
        self.description = config.get("collection_description", "AI-generated NFT artwork")
        self.symbol = config.get("collection_symbol", "NFT")

    def build_token_metadata(
        self,
        token_id: int,
        combo: dict,
        rarity_score: float,
        rarity_tier: str,
        image_filename: str,
        image_ipfs_hash: str = "",
    ) -> dict:
        """
        Build a single token's ERC-721 metadata object.
        Compatible with OpenSea, Rarible, and standard marketplaces.
        """
        attributes = []

        for layer_name, trait in sorted(combo.items()):
            if layer_name.startswith("_"):
                continue
            attributes.append({
                "trait_type": layer_name,
                "value": trait["name"],
            })

        # Add rarity attributes
        attributes.append({
            "trait_type": "Rarity Score",
            "value": rarity_score,
            "display_type": "number",
            "max_value": 100,
        })
        attributes.append({
            "trait_type": "Rarity Tier",
            "value": rarity_tier,
        })

        # Image URI — use IPFS if provided, otherwise local path
        if image_ipfs_hash:
            image_uri = f"ipfs://{image_ipfs_hash}"
        else:
            image_uri = image_filename

        metadata = {
            "name": f"{self.collection_name} #{token_id}",
            "description": self.description,
            "image": image_uri,
            "edition": token_id,
            "date": datetime.utcnow().isoformat() + "Z",
            "attributes": attributes,
            "compiler": "Fooocus NFT Generator",
        }

        return metadata

    def save_token_metadata(self, token_id: int, metadata: dict) -> str:
        """Save metadata JSON for a single token. Returns file path."""
        metadata_dir = os.path.join(self.output_dir, "metadata")
        os.makedirs(metadata_dir, exist_ok=True)

        file_path = os.path.join(metadata_dir, f"{token_id}.json")
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)

        return file_path

    def build_collection_manifest(self, all_tokens: list[dict]) -> dict:
        """
        Build a collection-level manifest (like OpenSea collection metadata).
        """
        # Trait rarity stats
        trait_counts = {}
        for token in all_tokens:
            for attr in token.get("attributes", []):
                trait_type = attr.get("trait_type", "")
                value = attr.get("value", "")
                if trait_type in ("Rarity Score", "Rarity Tier"):
                    continue
                if trait_type not in trait_counts:
                    trait_counts[trait_type] = {}
                trait_counts[trait_type][value] = trait_counts[trait_type].get(value, 0) + 1

        total = len(all_tokens)
        trait_rarity = {}
        for trait_type, values in trait_counts.items():
            trait_rarity[trait_type] = {
                v: {
                    "count": c,
                    "percentage": round((c / total) * 100, 2)
                }
                for v, c in sorted(values.items(), key=lambda x: x[1])
            }

        manifest = {
            "name": self.config.get("collection_name"),
            "description": self.config.get("collection_description"),
            "symbol": self.config.get("collection_symbol"),
            "total_supply": total,
            "generated_at": datetime.utcnow().isoformat() + "Z",
            "trait_rarity": trait_rarity,
            "compiler": "Fooocus NFT Generator",
        }
        return manifest

    def save_collection_manifest(self, all_tokens: list[dict]) -> str:
        """Save the collection manifest JSON. Returns file path."""
        manifest = self.build_collection_manifest(all_tokens)
        os.makedirs(self.output_dir, exist_ok=True)
        file_path = os.path.join(self.output_dir, "_collection_manifest.json")
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)
        print(f"  Saved collection manifest → {file_path}")
        return file_path
