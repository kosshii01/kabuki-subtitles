"""Local Japanese script/Whisper subtitle alignment. No media upload."""
import argparse
import csv
import difflib
import json
import re
import sys
import unicodedata
from pathlib import Path

FIELDS = ['id', 'speaker', 'original', 'modern', 'meaning']
def normalize(s):
    s = unicodedata.normalize('NFKC', s).lower()
    s = ''.join(chr(ord(c)-96) if 'ァ' <= c <= 'ヶ' else c for c in s)
    return ''.join(c for c in s if unicodedata.category(c)[0] in 'LN')

def transcribe(args):
    import torch
    import whisper
    if not torch.cuda.is_available():
        raise SystemExit('CUDA not available. Check NVIDIA driver and CUDA-enabled PyTorch.')
    print('GPU:', torch.cuda.get_device_name(0), 'CUDA:', torch.version.cuda, flush=True)
    model = whisper.load_model(args.model, device='cuda')
    for item in args.media:
        src = Path(item)
        out = Path(args.output) / (src.stem + '.whisper.json')
        out.parent.mkdir(parents=True, exist_ok=True)
        if out.exists() and not args.overwrite:
            print('Skipping existing:', out, flush=True)
            continue
        print('Transcribing:', src, flush=True)
        result = model.transcribe(str(src), language='ja', task='transcribe',
                                  word_timestamps=True, fp16=True,
                                  verbose=False, condition_on_previous_text=False,
                                  initial_prompt=args.prompt or None)
        tmp = out.with_suffix('.tmp')
        tmp.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
        tmp.replace(out)
        print('Saved:', out, flush=True)

def load_words(data):
    chars, spans = [], []
    for seg in data.get('segments', []):
        for word in seg.get('words', []):
            s, e = word.get('start'), word.get('end')
            if s is None or e is None or e <= s:
                continue
            n = normalize(word.get('word', ''))
            if not n:
                continue
            # Assign each normalized character the whole observed word interval.
            # Do not manufacture character timestamps.
            chars.extend(n)
            spans.extend([(float(s), float(e))] * len(n))
    if not spans:
        raise ValueError('No word timestamps in JSON')
    return ''.join(chars), spans

def alignment(rows, data, threshold=.55, max_span=18.0):
    recognized, spans = load_words(data)
    strings = [normalize(row['modern'] or row['original']) for row in rows]
    expected = ''.join(strings)
    # Global monotonic sequence alignment. It can fail on repeated lines or
    # dialect changes; report uncertainty rather than force a subtitle.
    matcher = difflib.SequenceMatcher(None, expected, recognized, autojunk=False)
    mapping = {}
    for a, b, n in matcher.get_matching_blocks():
        if n >= 2:
            mapping.update((a+i, b+i) for i in range(n))
    output, base, previous_end = [], 0, 0.0
    for row, s in zip(rows, strings):
        hits = [mapping[i] for i in range(base, base+len(s)) if i in mapping]
        base += len(s)
        score = len(hits)/max(1, len(s))
        start = end = None
        reason = 'unmatched'
        if hits:
            start, end = spans[hits[0]][0], spans[hits[-1]][1]
            if score < threshold:
                reason = 'low_coverage'
            elif end-start > max_span:
                reason = 'long_span'
            elif start < previous_end - .2:
                reason = 'overlap'
            elif end <= start:
                reason = 'invalid_time'
            elif hits[-1]-hits[0]+1 > max(12, len(s)*3):
                reason = 'large_asr_gap'
            else:
                start = max(start, previous_end)
                if end-start < .15:
                    reason = 'too_short'
                else:
                    reason = 'matched_draft'
                    previous_end = end
        output.append({**row, 'start': start, 'end': end, 'coverage': round(score,3), 'status': reason})
    return output

def anchored_alignment(rows, data, anchors, threshold=.55, max_span=18.0):
    """Align independently inside explicit row-ID/time windows."""
    id_index = {row['id']:i for i,row in enumerate(rows)}
    bounds = [(id_index[str(a['id'])], float(a['time'])) for a in anchors]
    if bounds != sorted(bounds) or len(bounds) < 2:
        raise ValueError('Anchors must be sorted by row and time.')
    if any(b[0] <= a[0] or b[1] <= a[1] for a,b in zip(bounds,bounds[1:])):
        raise ValueError('Anchor indices and times must strictly increase.')
    result = []
    def skipped(part):
        return [{**r,'start':None,'end':None,'coverage':0,'status':'outside_anchor'} for r in part]
    result.extend(skipped(rows[:bounds[0][0]]))
    for (a,t0),(b,t1) in zip(bounds,bounds[1:]):
        words = [w for seg in data.get('segments', []) for w in seg.get('words', [])
                 if w.get('start') is not None and w.get('end') is not None
                 and w['end'] > w['start'] and t0 <= (w['start']+w['end'])/2 < t1]
        if not words:
            result.extend(skipped(rows[a:b]))
        else:
            result.extend(alignment(rows[a:b], {'segments':[{'words':words}]}, threshold, max_span))
    result.extend(skipped(rows[bounds[-1][0]:]))
    return result

def fill_estimates(rows, anchors):
    """Fill otherwise silent gaps using weighted interpolation, visibly marked."""
    r = [dict(x) for x in rows]
    ids = {x['id']:i for i,x in enumerate(r)}
    bounds = [(ids[str(a['id'])],float(a['time'])) for a in anchors]
    for (a,t0),(b,t1) in zip(bounds,bounds[1:]):
        j = a
        prev = t0
        while j < b:
            if r[j]['status']=='matched_draft':
                prev=max(prev,r[j]['end']);j+=1;continue
            k=j+1
            while k<b and r[k]['status']!='matched_draft':k+=1
            end=min(t1,r[k]['start']) if k<b else t1
            weights=[max(5,len(x['modern'])) for x in r[j:k]]
            total=sum(weights)
            if end-prev >= .7*len(weights):
                start=prev
                for idx,w in zip(range(j,k),weights):
                    stop=start+(end-prev)*w/total
                    if stop-start>=.35:
                        r[idx].update(start=start,end=stop,status='estimated')
                    start=stop
            j=k
    previous_end=0.0
    for row in r:
        if row['status'] not in ('matched_draft','estimated'): continue
        row['start']=max(previous_end,row['start'])
        if row['end']-row['start']<.15:
            row['status']='overlap'
        else:
            previous_end=row['end']
    return r

PALETTE=['&H003CDEFF','&H00E5F9A1','&H00C5A9FF','&H00EEAAFF','&H00FFC9A2','&H00FFB9D9','&H00A9F4FF']
def timecode(t):
    n=round(t*100); h,n=divmod(n,360000); m,n=divmod(n,6000); s,n=divmod(n,100)
    return f'{h}:{m:02}:{s:02}.{n:02}'
def escape(t):
    return t.replace('\\','＼').replace('{','（').replace('}','）').replace('\n',r'\N')
def ass(rows, mode, include_estimated=False):
    speakers = list(dict.fromkeys(r['speaker'] for r in rows))
    styles = {speaker: f'P{i}' for i,speaker in enumerate(speakers)}
    header = '''[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
'''
    for i, p in enumerate(speakers):
        header+=f'Style: {styles[p]},Yu Gothic,48,{PALETTE[i%len(PALETTE)]},&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,2,100,100,62,1\n'
    header+='\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n'
    for row in rows:
        if row['status']!='matched_draft' and not (include_estimated and row['status']=='estimated'):
            continue
        if mode=='dual':
            if not row['meaning'].strip():
                continue
            body=r'{\fs44\b1}'+escape(row['modern']) + r'\N{\fs37\b0\c&HFFFFFF&}' + escape(row['meaning'])
        else:
            body=escape(row[mode])
        if not body:
            continue
        body=r'{\fs32}【'+('推定：' if row['status']=='estimated' else '')+escape(row['speaker'])+r'】{\fs48}\N'+body
        end=row['end']
        if row['status']=='estimated':
            end=min(end,row['start']+max(4.5,min(12.0,(len(row['modern'])+len(row['meaning']))/7.0)))
        header+=f"Dialogue: 0,{timecode(row['start'])},{timecode(end)},{styles[row['speaker']]},,0,0,0,,{body}\n"
    return header

def align(args):
    with open(args.script, encoding='utf-8-sig', newline='') as f:
        reader=csv.DictReader(f)
        if not set(FIELDS).issubset(reader.fieldnames or []):
            raise ValueError('CSV columns needed: '+','.join(FIELDS))
        rows=[{k:r[k] or '' for k in FIELDS} for r in reader]
    data=json.loads(Path(args.asr).read_text(encoding='utf-8-sig'))
    if args.anchors:
        anchors = json.loads(Path(args.anchors).read_text(encoding='utf-8-sig'))
        result=anchored_alignment(rows,data,anchors,args.threshold,args.max_span)
    else:
        result=alignment(rows,data,args.threshold,args.max_span)
    output=Path(args.output); output.mkdir(parents=True,exist_ok=True)
    with (output/'review.csv').open('w', encoding='utf-8-sig', newline='') as f:
        writer=csv.DictWriter(f,fieldnames=FIELDS+['start','end','coverage','status'])
        writer.writeheader();writer.writerows(result)
    for mode in ['original','modern','meaning','dual']:
        if mode in ['meaning','dual'] and not any(r['meaning'].strip() for r in result):
            continue
        (output/(mode+'.ass')).write_text(ass(result,mode),encoding='utf-8-sig')
    if args.anchors and args.include_estimated:
        estimate=fill_estimates(result,anchors)
        for mode in ['original','modern','meaning','dual']:
            if mode in ['meaning','dual'] and not any(r['meaning'].strip() for r in estimate):
                continue
            (output/(mode+'-estimated.ass')).write_text(ass(estimate,mode,True),encoding='utf-8-sig')
        with (output/'estimated-review.csv').open('w',encoding='utf-8-sig',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=FIELDS+['start','end','coverage','status'])
            writer.writeheader();writer.writerows(estimate)
    count=sum(r['status']=='matched_draft' for r in result)
    print(f'Matched draft: {count}/{len(result)}. Review CSV includes all rejected rows.')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='command',required=True)
    t=sub.add_parser('transcribe')
    t.add_argument('media', nargs='+');t.add_argument('--output',default='private/asr')
    t.add_argument('--model',default='large-v3');t.add_argument('--prompt',default='')
    t.add_argument('--overwrite',action='store_true');t.set_defaults(func=transcribe)
    a=sub.add_parser('align')
    a.add_argument('--script',required=True);a.add_argument('--asr',required=True)
    a.add_argument('--output',required=True);a.add_argument('--threshold',type=float,default=.55)
    a.add_argument('--include-estimated',action='store_true');a.add_argument('--anchors',help='Optional JSON list of row ID / time boundary pairs');a.add_argument('--max-span',type=float,default=18);a.set_defaults(func=align)
    args=p.parse_args();args.func(args)
if __name__=='__main__':main()
