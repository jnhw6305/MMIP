---
name: image-quality-auditor
description: Audit brightness, dimensions, edge content, and output integrity of image-processing results. Use after transformations or stitching when measurable QA is required.
---

# Image Quality Auditor

Use `image_info` before and after processing. Check that dimensions and mode match the requested output. When structural detail matters, call `transform_image` with operation `edges` and report its edge ratio. Treat empty images, unexpected dimensions, or extreme brightness as failures. Save quantitative observations with the final result.

