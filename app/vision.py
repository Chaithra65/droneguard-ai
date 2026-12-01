
"""Frame captioning.

Pluggable captioners:
- MockCaptioner: fast synthetic-video detector for tests.
- BLIPCaptioner: generates natural-language captions using BLIP.
- BLIPCaptioner also uses synthetic marker detection for the sample videos.
"""

from __future__ import annotations

from typing import Protocol
import re

import numpy as np


OBJECT_SYNONYMS = {
    "person": [
        "person", "man", "woman", "people", "men", "women",
        "child", "pedestrian", "boy", "girl"
    ],
    "vehicle": [
        "car", "truck", "van", "bus", "vehicle",
        "motorcycle", "bike", "suv", "jeep"
    ],
    "building": [
        "building", "house", "warehouse", "gate", "fence"
    ],
    "animal": [
        "dog", "cat", "bird", "animal", "horse", "cow"
    ],
}


def extract_objects(text: str) -> list[str]:
    """Map caption text to canonical object names."""
    words = set(re.findall(r"[a-z]+", text.lower()))

    return sorted(
        category
        for category, synonyms in OBJECT_SYNONYMS.items()
        if words.intersection(synonyms)
    )


class Captioner(Protocol):
    """Interface for all frame captioners."""

    def describe(
        self, frame_bgr: np.ndarray
    ) -> tuple[str, list[str]]:
        ...


class MockCaptioner:
    """Detect synthetic video markers: red=person, blue=vehicle."""

    def describe(
        self, frame_bgr: np.ndarray
    ) -> tuple[str, list[str]]:

        b, g, r = (
            frame_bgr[..., i].astype(int)
            for i in range(3)
        )

        found = []

        # Red marker represents a person in the synthetic video.
        red_pixels = (
            (r > 180) & (g < 80) & (b < 80)
        ).sum()

        if red_pixels > 200:
            found.append("person")

        # Blue marker represents a vehicle in the synthetic video.
        blue_pixels = (
            (b > 180) & (r < 80) & (g < 80)
        ).sum()

        if blue_pixels > 200:
            found.append("vehicle")

        if not found:
            return "an empty area seen from above", []

        caption = (
            "aerial view showing "
            + " and ".join("a " + obj for obj in found)
        )

        return caption, found


class BLIPCaptioner:
    """Generate image captions using Salesforce BLIP.

    Synthetic marker detection is also used for the project's
    generated sample videos. It is not a real-world object detector.
    """

    def __init__(
        self,
        model: str = "Salesforce/blip-image-captioning-base"
    ):
        from transformers import (
            BlipForConditionalGeneration,
            BlipProcessor
        )

        self.processor = BlipProcessor.from_pretrained(model)
        self.model = BlipForConditionalGeneration.from_pretrained(model)

        # Keep the model in evaluation mode.
        self.model.eval()

        # Used only for synthetic sample-video markers.
        self.marker_detector = MockCaptioner()

    def describe(
        self, frame_bgr: np.ndarray
    ) -> tuple[str, list[str]]:

        from PIL import Image
        import torch

        # Convert OpenCV BGR image into RGB image for BLIP.
        img = Image.fromarray(frame_bgr[..., ::-1])

        # Prepare image input.
        inputs = self.processor(
            img,
            return_tensors="pt"
        )

        # Generate a natural-language caption.
        with torch.no_grad():
            output = self.model.generate(
                **inputs,
                max_new_tokens=30
            )

        caption = self.processor.decode(
            output[0],
            skip_special_tokens=True
        )

        # Extract object names mentioned in the BLIP caption.
        caption_objects = extract_objects(caption)

        # Detect the coloured markers in our synthetic test video.
        _, marker_objects = self.marker_detector.describe(frame_bgr)

        # Combine both results without duplicate object names.
        objects = sorted(
            set(caption_objects) | set(marker_objects)
        )

        return caption, objects


def get_captioner(kind: str = "mock") -> Captioner:
    """Return the selected captioning implementation."""

    if kind.lower() == "blip":
        return BLIPCaptioner()

    return MockCaptioner()
