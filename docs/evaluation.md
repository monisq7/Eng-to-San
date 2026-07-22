# Evaluation protocol

Automatic metrics are necessary but insufficient for Sanskrit. Use sacreBLEU for BLEU and chrF; use COMET only after validating that the selected COMET model behaves credibly for Sanskrit and Devanagari output.

## Required test split metadata

For each example retain source, one or more expert references, domain, register, period/style target, named-entity policy, and annotator provenance. Never evaluate on training or prompt-construction material.

## Human evaluation rubric

Blindly rate randomized system outputs on 1–5 scales for adequacy, fluency, grammaticality, semantic disambiguation, and style. Add a forced-choice comparison against the frozen baseline and collect error tags: lexical sense, kāraka/vibhakti, agreement, verb morphology, Sandhi, named entity, hallucination, and omission.

Report inter-annotator agreement, confidence intervals, failure slices, and cost per accepted translation. Publish no aggregate claim without its test-set version and model/rule configuration.
