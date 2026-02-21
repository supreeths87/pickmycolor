# Roadmap

## Phase 1: MVP (1-2 weeks)
- single image upload
- segmentation masks
- shirt recolor preview (10 colors)
- background recolor preview (10 colors)
- simple ranking with contrast + harmony
- top 5 and bottom 5 with reasons

## Phase 2: Stronger Ranking (2-4 weeks)
- better skin undertone detection
- weighted scoring with calibration dataset
- support combined shirt+background variants
- add confidence and failure conditions

## Phase 3: Productization
- save sessions/projects
- export PDF report
- user feedback loop ("this looked good/bad")
- personalized model tuning

## Success Metrics
- Agreement rate with human stylists
- User selection rate from top recommendations
- Re-run consistency for same photo
- Latency per image

## Minimal API Contract (example)
- `POST /analyze`
  - input: image
  - output: analysis_id, masks quality, candidate list
- `GET /recommendations/{analysis_id}`
  - output: ranked variants + evidence scores + explanation text
