"""
traits.py — Trait layer system with weighted random selection.
Handles unique combination generation and rarity scoring.
"""

import random
import json
import math
from typing import Optional


class TraitSystem:
    """Manages NFT trait layers with weighted rarity selection."""

    def __init__(self, config: dict):
        self.traits_config = config.get("traits", {})
        self.total_supply = config.get("total_supply", 100)

    def pick_trait(self, layer_name: str, seed: Optional[int] = None) -> tuple[str, dict]:
        """
        Pick a single trait value for a layer using weighted random selection.
        Returns (trait_name, trait_data).
        """
        if seed is not None:
            random.seed(seed)

        layer = self.traits_config.get(layer_name, {})
        values = layer.get("values", {})
        if not values:
            return "None", {}

        names = list(values.keys())
        weights = [values[n].get("weight", 1) for n in names]
        chosen = random.choices(names, weights=weights, k=1)[0]
        return chosen, values[chosen]

    def generate_combination(self, combination_seed: Optional[int] = None) -> dict:
        """
        Generate a full set of trait selections for one NFT.
        Returns a dict: {layer_name: {name, prompt, weight}}
        """
        if combination_seed is not None:
            random.seed(combination_seed)

        combo = {}
        for layer_name, layer_data in self.traits_config.items():
            values = layer_data.get("values", {})
            names = list(values.keys())
            weights = [values[n].get("weight", 1) for n in names]
            chosen_name = random.choices(names, weights=weights, k=1)[0]
            chosen_data = values[chosen_name]
            combo[layer_name] = {
                "name": chosen_name,
                "prompt": chosen_data.get("prompt", ""),
                "rarity_weight": chosen_data.get("weight", 1),
            }
        return combo

    def build_prompt(self, combo: dict, config: dict) -> str:
        """
        Build a full generation prompt from a trait combination.
        """
        prefix = config.get("base_prompt_prefix", "")
        suffix = config.get("base_prompt_suffix", "")

        trait_prompts = []
        for layer_name, trait in sorted(combo.items(), key=lambda x: self._layer_weight(x[0])):
            p = trait.get("prompt", "")
            if p:
                trait_prompts.append(p)

        parts = [p for p in [prefix] + trait_prompts + [suffix] if p]
        return ", ".join(parts)

    def _layer_weight(self, layer_name: str) -> int:
        return self.traits_config.get(layer_name, {}).get("weight", 99)

    def generate_unique_combinations(self, count: int, max_attempts: int = 10000) -> list[dict]:
        """
        Generate `count` unique trait combinations.
        Returns list of combo dicts.
        """
        unique = []
        seen = set()
        attempts = 0

        while len(unique) < count and attempts < max_attempts:
            attempts += 1
            seed = random.randint(0, 2**32 - 1)
            combo = self.generate_combination(combination_seed=seed)
            key = self._combo_key(combo)

            if key not in seen:
                seen.add(key)
                combo["_seed"] = seed
                unique.append(combo)

        if len(unique) < count:
            print(f"  Warning: Only generated {len(unique)} unique combinations "
                  f"(requested {count}). Consider adding more trait values.")
        return unique

    def _combo_key(self, combo: dict) -> str:
        return "|".join(
            f"{k}:{v['name']}"
            for k, v in sorted(combo.items())
            if not k.startswith("_")
        )

    def calculate_rarity_score(self, combo: dict) -> float:
        """
        Calculate a rarity score (0-100) for a combination.
        Lower total weight = rarer = higher score.
        """
        total_weight = 1
        for layer_name, trait in combo.items():
            if layer_name.startswith("_"):
                continue
            layer = self.traits_config.get(layer_name, {})
            values = layer.get("values", {})
            total_possible_weight = sum(v.get("weight", 1) for v in values.values())
            trait_weight = trait.get("rarity_weight", 1)
            if total_possible_weight > 0:
                total_weight *= (trait_weight / total_possible_weight)

        # Convert to 0-100 scale (lower probability = higher rarity score)
        if total_weight > 0:
            score = min(100, max(0, -math.log10(total_weight) * 25))
        else:
            score = 100
        return round(score, 2)

    def get_rarity_tier(self, score: float) -> str:
        """Map rarity score to a tier name."""
        if score >= 80:
            return "Legendary"
        elif score >= 60:
            return "Epic"
        elif score >= 40:
            return "Rare"
        elif score >= 20:
            return "Uncommon"
        else:
            return "Common"
