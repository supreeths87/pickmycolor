# Architecture

## 1. System Components
- Web UI: uploads image, shows ranked previews and evidence.
- API service: orchestrates segmentation, recoloring, scoring.
- CV engine: creates semantic masks (skin/shirt/background).
- Color engine: creates candidate palettes and applies recolor.
- Scoring engine: computes interpretable metrics.
- Report engine: creates recommendation cards + JSON evidence.

## 2. Data Flow
1. User uploads portrait.
2. API normalizes image (size, orientation, color space).
3. Segmentation creates masks.
4. Candidate palettes generated:
   - shirt colors (e.g., 24 swatches)
   - background colors (e.g., 20 swatches)
5. Recoloring produces N variants.
6. Scoring computes weighted score for each variant.
7. Ranking returns best/worst sets with reasons.

## 3. Scoring Formula (example)
TotalScore =
- 0.35 * SkinHarmony
- 0.25 * ShirtBackgroundContrast
- 0.20 * FaceBackgroundSeparation
- 0.10 * SaturationBalance
- 0.10 * VisualComfort

Keep each metric in [0,1], expose all sub-scores for transparency.

## 4. Explainability Requirements
Each recommendation must include:
- dominant colors and hex
- LAB distance values
- contrast ratio
- rule trigger examples ("cool undertone + jewel tone")
- confidence score

## 5. Recommended Models
- Person/shirt/background segmentation: SAM or DeepLabV3 class masks
- Face parsing/skin mask: MediaPipe + skin-tone filtering

## 6. Quality Risks
- Poor lighting can bias undertone inference.
- Patterned shirts may recolor less accurately.
- Very low-resolution images may reduce ranking confidence.

Mitigation: confidence thresholds + "insufficient evidence" state.
