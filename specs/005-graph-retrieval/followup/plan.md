# Plan

1. Freeze requirements and synthetic safety/routing expectations.
2. Add src/retrieval_v2 without editing any frozen retrieval or graph sources.
3. Run approved dev-only cache-based calibration against plain flat, v1 graph and
   routed-flat; compare reference-first settings at budgets 4/8/16. Select on dev
   macro/all-required recall, record every candidate and no held-out access.
4. Freeze implementation/settings before fresh source/gold authoring.
5. Extract unused article families from the pinned primary PDF using a separately
   parameterized, source-specific candidate extractor; stop ambiguous units.
6. Prepare concrete source and gold review packs, with scoped point dates,
   explicit extraction limits and reference-resolution flags. Ask for new review.
7. After approval, isolated combined corpus/index and sequential final confirmation
   with identical vectors/budgets/controls. Preserve every older result. Stop 006.
