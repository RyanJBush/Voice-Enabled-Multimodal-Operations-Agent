# Models, dependencies and measured environment

Final selection executed locally on 2026-11-15: Granite Vision 3.2 2B through Ollama 0.40.12 and faster-whisper small on CPU int8. The earlier Qwen candidate was not selected and no Qwen terms are claimed for this project.

## Model weights (separate from runtime libraries)

- Granite Vision: IBM's [upstream card](https://huggingface.co/ibm-granite/granite-vision-3.2-2b/raw/main/README.md) declares Apache 2.0. The [Ollama distribution](https://ollama.com/library/granite3.2-vision:2b) also displays Apache 2.0. Both were opened during completion review. The executed package digest is `3be41a661804ad72cd08269816c5a145f1df6479ad07e2b3a7e29dba575d2669`; the local Ollama API reports 2,437,852,465 bytes and Q4_K_M. This is installed package size, not measured network-transfer bytes or peak VRAM.
- Speech: the [Systran small model card](https://huggingface.co/Systran/faster-whisper-small/raw/main/README.md) declares MIT. The installed revision is `536b0662742c02347bc0e980a01041f333bce120`; the four local weight/tokenizer/config files total 486,212,372 bytes, recorded during setup. Named-file SHA-256 is `1066d1affff5cfb42c5cf85581181f8aa2cbf348fc253ad03dc8a67f40bed145`. The pinned-revision card URL could not be fetched in this completion review; the current card was checked, and the earlier review confirmed the model's MIT metadata.

Weights are not redistributed in the handoff archive. Tags are mutable: compare the run's recorded digest with the local package before claiming an equivalent reproduction.

## Runtime libraries

The [faster-whisper v1.2.1 license](https://raw.githubusercontent.com/SYSTRAN/faster-whisper/v1.2.1/LICENSE) is MIT; [Ollama's source license](https://raw.githubusercontent.com/ollama/ollama/main/LICENSE) is MIT; [Pillow 11.3.0](https://raw.githubusercontent.com/python-pillow/Pillow/11.3.0/LICENSE) uses MIT-CMU. These primary license texts were opened separately from model cards. Installed PyAV 18.1.0 metadata declares BSD-3-Clause and CTranslate2 4.9.0 metadata declares MIT. These package declarations do not audit bundled native/FFmpeg components or all transitive distribution obligations.

`requirements-tested.txt` captures installed versions. `evidence/dependency-inventory.json` records installed metadata (including missing declarations) rather than inferring licenses. This is not a comprehensive legal/transitive audit. No third-party binaries or weight files are included in the archive.

## Measured execution environment

Local inspection confirmed NVIDIA GeForce RTX 4060 Laptop GPU, Intel UHD Graphics and 16,869,634,048 physical RAM bytes (approximately 15.71 GiB). Python is 3.12.5. Ollama reports 0.40.12. Genuine vision/speech runs succeeded on this laptop; exact GPU offload, peak RAM/VRAM and clean-machine compatibility were not measured. Provider usage/cost is null/unmetered, not an invented dollar estimate.

Precise bounding boxes were not produced by the earlier coordinate probe. Current citations explicitly cover the whole image with unverified localization. Model extraction still makes errors; final supported scalar-metric synthesis is deliberately narrower than a general vision assistant. The offline typed/spoken repeat passed with disconnected physical adapters and Wi-Fi restored. See `benchmark/REPORT-run-002.md` for measured behavior and limits.
