---
name: panorama-planner
description: Plan and verify ordered overlapping images for horizontal panorama stitching. Use for image-stitching tasks; do not use for unrelated single-image edits.
---

# Panorama Planner

Before stitching, inspect every input with `image_info`. Confirm equal heights and a plausible overlap. Preserve left-to-right order. Use `stitch_images` with the known or estimated overlap, then inspect the output dimensions: expected width is the sum of widths minus overlap for every adjacent pair. Record this check in the ReAct observation.

