# Evidence Design

## What counts as evidence
- Quantitative metrics: contrast, LAB distances, harmony score
- Visual proof: side-by-side original vs recolored previews
- Rule-based rationale: short explanation tied to metrics

## Evidence Card Schema
```json
{
  "variant_id": "shirt_royal_blue_bg_warm_gray",
  "rank": 1,
  "total_score": 0.87,
  "scores": {
    "skin_harmony": 0.91,
    "shirt_bg_contrast": 0.83,
    "face_bg_separation": 0.86,
    "saturation_balance": 0.82,
    "visual_comfort": 0.88
  },
  "palette": {
    "shirt": "#2D5BFF",
    "background": "#D9D3C7"
  },
  "evidence": [
    "Shirt hue aligns with cool undertone cluster",
    "Face-background separation above threshold (0.80)",
    "No over-saturation detected"
  ],
  "confidence": 0.84
}
```

## Ranking Output
- Return `top_recommendations` and `avoid_recommendations`.
- Include confidence and a minimum evidence threshold.
- If confidence is low, explicitly report: "insufficient evidence".
