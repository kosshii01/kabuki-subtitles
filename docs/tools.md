# Kabuki Subtitles

日本語の古典芸能の台本とローカル音声認識を照合し、色分けしたASS字幕の下書きと確認用CSVを作る試作ツールです。

## Windows / NVIDIA RTX 50 series

Prerequisites: Python 3.11 (64-bit), FFmpeg on PATH, NVIDIA driver compatible with CUDA 12.8.
Run from PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
.\.venv\Scripts\python.exe .\kabuki_subtitles.py transcribe "C:\path\performance.mp4" --output private\asr --prompt "歌舞伎、半次、久六、佐兵衛、駱駝、カンカンノウ"
```

The first run downloads the large-v3 model. Recognition runs on your GPU and writes word-level timestamp JSON locally. The prompt is optional and can bias recognition. Existing output files are skipped unless --overwrite is passed. The model may require several GB of disk and VRAM. No cloud transcription service is used.

## Align

Prepare UTF-8 CSV with columns:

```csv
id,speaker,original,modern,meaning
1,人物A,今日は良い天氣だ。,今日は良い天気だ。,今日は晴れている。
```

```powershell
.\.venv\Scripts\python.exe .\kabuki_subtitles.py align --script works\rakuda\texts\dialogue.csv --asr private\asr\performance.whisper.json --output private\aligned
```

Output: original.ass, modern.ass, meaning.ass and dual.ass (where meaning is supplied), and review.csv. It uses monotonic character matching between normalized script and recognized words; times use Whisper word boundaries. Low-coverage, long-span and overlapping candidates are omitted from ASS and retained in CSV. Matched rows are also drafts, not validated dialogue. Coverage is not statistical confidence. Repeated phrases, singing, archaic wording, dialect, improvisation, noise, and OCR errors may produce false alignments. Review against audio before using. The tool does not translate automatically.

Tests: `python -m unittest discover -s tests -v`.

## Data

No performance recordings or actual production transcripts are distributed. Historical source OCR and script-derived draft subtitles are documented under works/. Keep local source material and outputs in private/. Use media and texts you are authorized to process and verify rights before sharing any resulting subtitles. The example is invented. This project is an independent prototype and is not affiliated with any theater or broadcaster.

## References

- https://github.com/openai/whisper
- https://pytorch.org/blog/pytorch-2.7/
- https://pytorch.org/get-started/previous-versions/

### Anchor-based alignment

For long or substantially altered performances, use a JSON list of script row ID/time pairs:

```powershell
.\.venv\Scripts\python.exe .\kabuki_subtitles.py align --script works\rakuda\texts\dialogue.csv --asr private\asr\performance.whisper.json --output private\aligned --anchors works\rakuda\subtitles\2016\anchors.json --threshold 0.55 --max-span 14 --include-estimated
```

The optional estimated output fills gaps and marks interpolated cues visibly; always review against the recording. Use anchors matching the actual performance year.
