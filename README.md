# PickMyColor

PickMyColor is an app concept that takes one person image as input and previews multiple shirt colors and background colors, then ranks what works best (and worst) for that person with evidence.

## Goal
Build an application that:
1. Accepts a single portrait image.
2. Segments person regions (face, hair, shirt) and background.
3. Recolors shirt and background with many candidate colors.
4. Scores each color combination using explainable criteria.
5. Produces ranked recommendations with visual and numeric evidence.

## Evidence-first Output
For every recommendation, the app should provide:
- Preview image
- Palette and color names/hex values
- Readability/contrast metrics
- Skin undertone compatibility score
- Harmony score (complementary/analogous/triadic rules)
- Confidence and reason text

## Suggested Tech Stack (MVP)
- Frontend: Next.js + Tailwind CSS
- Backend/API: Python FastAPI
- CV/ML: Segment Anything (or U^2-Net), OpenCV, scikit-image
- Color science: `colormath`, CIE LAB/DeltaE metrics
- Storage: local disk (MVP), then S3

## Core Pipeline
1. Upload image.
2. Detect/segment:
   - face/skin mask
   - shirt region mask
   - background mask
3. Infer skin undertone from sampled skin LAB values.
4. Generate candidate shirt and background colors.
5. Apply recoloring while preserving shadows/highlights.
6. Score each variant:
   - skin-cloth harmony
   - shirt-background contrast
   - face-background separation
   - saturation balance
7. Rank and return top/bottom options.
8. Generate evidence cards and downloadable report.

## Repository Layout
```text
pickmycolor/
  README.md
  .gitignore
  docs/
    ARCHITECTURE.md
    ROADMAP.md
    EVIDENCE.md
```

## Quick Start (build plan)
1. Build segmentation service.
2. Build recoloring module.
3. Implement scoring engine.
4. Build ranking + evidence APIs.
5. Build a UI gallery with sortable results.

See `docs/ARCHITECTURE.md` and `docs/ROADMAP.md` for implementation details.
