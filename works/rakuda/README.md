# 眠駱駝物語（らくだ）

岡鬼太郎（1872–1943）作。上方落語「らくだ」を題材とする歌舞伎脚本。

## 原典

- 岡鬼太郎「眠駱駝物語」『現代日本文学全集 第35篇 現代戯曲名作集』改造社、1929年、pp.218–231。
- 国立国会図書館デジタルコレクション PID 1883374、請求記号 918.6-G295。
- [書誌・権利情報](https://ndlsearch.ndl.go.jp/books/R100000039-I1883374)（著作権情報 pdm）
- [原資料](https://dl.ndl.go.jp/pid/1883374) / [DOI](https://doi.org/10.11501/1883374)
- [国立国会図書館コンテンツの転載方針](https://www.ndl.go.jp/use/reproduction/)

## テキスト

| ファイル | 内容 |
| --- | --- |
| [ocr_raw.txt](texts/ocr_raw.txt) | 提供された7コマのOCRテキストを順番に結合（改行正規化・コマ間空行追加のみ） |
| [original.txt](texts/original.txt) | 台詞抽出・旧字体旧仮名の暫定校訂（舞台指示は省略。画像全行照合未完） |
| [modern.txt](texts/modern.txt) | 新字体・現代仮名遣いの暫定版。口調を保持（意訳ではない） |
| [translation.txt](texts/translation.txt) | 全532台詞区間の現代語意訳（AIによる初稿・要校閲） |
| [parallel.md](texts/parallel.md) | 台詞単位の原文・現代仮名遣い・現代語意訳対照 |
| [dialogue.csv](texts/dialogue.csv) | 台詞ID・人物・原文・現代仮名遣い・意訳欄（全532区間記入済み） |

原典OCRの誤認識・段組による順序乱れが残る。校訂は暫定で、原画像との全行再照合・現代語意訳の校閲は未完。原典テキストには現代公演独自の追加台詞を組み込んでいない。

## 公演別字幕

2016年版・2021年版を対象に、Whisper単語時間に基づく原典台本の字幕化を進めている。実際の上演台詞の完全な逐語字幕ではない。照合不能箇所は無理に字幕を付けない。

| 公演 | 台本照合候補 | 推定を含む字幕 | 原文 | 現代仮名遣い |
| --- | ---: | ---: | --- | --- |
| 2016年（市川染五郎・尾上松緑） | 183/532 | 526/532 | [照合候補](subtitles/2016/original.ass) / [推定混在](subtitles/2016/original-estimated.ass) | [照合候補](subtitles/2016/modern.ass) / [推定混在](subtitles/2016/modern-estimated.ass) |
| 2021年（中村芝翫・片岡愛之助） | 128/532 | 518/532 | [照合候補](subtitles/2021/original.ass) / [推定混在](subtitles/2021/original-estimated.ass) | [照合候補](subtitles/2021/modern.ass) / [推定混在](subtitles/2021/modern-estimated.ass) |

- 普通のASSは文字一致率0.55以上等の規則を通った候補のみ（聴取確認済みという意味ではない）。
- estimated版は未照合台詞を場面時刻と既存候補の間に配置した参考版。推定箇所には画面上で「推定」と表示する。公演実際の台詞・映像に合わない場合がある。
- review.csv、estimated-review.csvには各台詞の候補時間・文字一致率・採否を収録。anchors.jsonは照合に使用した概算場面境界。文字一致率は認識正解率ではない。
- 2021年の終幕は原典と異なる可能性があるため末尾の一部を字幕に含めていない。
- 字幕のテキストは原典由来。公演録音・映像は非公開。Windowsで生成した未校正のWhisper認識本文・単語時刻は別フォルダに収録。現代語意訳と併記字幕を追加した。

## 意訳・併記字幕（原典ベース）

| 公演 | 意訳のみ（推定混在） | 現代仮名遣い＋意訳（推定混在） |
| --- | --- | --- |
| 2016 | [ASS](subtitles/2016/meaning-estimated.ass) | [ASS](subtitles/2016/dual-estimated.ass) |
| 2021 | [ASS](subtitles/2021/meaning-estimated.ass) | [ASS](subtitles/2021/dual-estimated.ass) |

一致候補のみの meaning.ass / dual.ass も同梱。いずれも原典台本に基づくもので、実際の公演固有の台詞の逐語再現ではない。

## Windows版Whisper認識データ（未校正）

ユーザー提供のWindowsで生成したJSON原本を、内容を変更せずgzip圧縮して収録。TXTは同じJSONの `text` フィールドをUTF-8で抽出した全文。原典ベースの校訂済みテキストや逐語確認済み字幕とは異なる。誤認識・脱落・話者誤判定等の可能性がある。

| 公演 | 認識全文 | JSON原本（単語時刻含む） | 区間数 | 単語時刻数 |
| --- | --- | --- | ---: | ---: |
| 2016 | [TXT](transcripts/2016.txt) | [JSON.gz](transcripts/2016.whisper.json.gz) | 872 | 9,592 |
| 2021 | [TXT](transcripts/2021.txt) | [JSON.gz](transcripts/2021.whisper.json.gz) | 1,048 | 10,525 |

圧縮前JSONのSHA-256:
- 2016: `9c172b6bb9423843329f21fa4791e909d7c4a4cf78d6379dfb2b0fa5691744b0`
- 2021: `56ac390347920b310f4bd50b2166d7e956beb4bea60bdb65d1b2ea3084b36ac3`

JSON.gz は7-Zip等で展開可能。現代公演の認識データに関する権利は原典の著作権状態とは別であり、自由な再利用を保証するものではない。
