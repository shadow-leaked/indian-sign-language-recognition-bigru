"""Aggregate research exports; no sample identifiers, PINs or landmarks."""
import csv, json, hashlib, math
from pathlib import Path
from datetime import datetime, timezone

def summary(db):
    return dict(db.execute("SELECT COALESCE(r.state,'pending'),COUNT(*) FROM captures c LEFT JOIN reviews r ON c.id=r.capture_id GROUP BY COALESCE(r.state,'pending')"))

def candidates(directory, parent):
    result=[]
    for p in sorted(Path(directory).glob('candidate_*/manifest.json')):
        try:
            m=json.loads(p.read_text(encoding='utf-8')); ck=p.parent/'candidate.pt'
            if m['parent_sha256'].lower()!=parent.lower() or hashlib.sha256(ck.read_bytes()).hexdigest()!=m['sha256'].lower(): continue
            row={'name':p.parent.name}
            for key in ('baseline','candidate'):
                for metric in ('accuracy','macro_f1'):
                    v=float(m[key][metric]); assert math.isfinite(v) and 0<=v<=1
                    row[key+'_'+metric]=v
            result.append(row)
        except (OSError,ValueError,KeyError,TypeError,AssertionError): continue
    return result

def export(directory, counts, models):
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib import colors
    stamp=datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f'); out=Path(directory)/('research_'+stamp); out.mkdir(parents=True)
    data={'generated_utc':stamp,'feedback_counts':counts,'historical_validation':{'accuracy':.9051724137931034,'macro_f1':.9059523809523811},'candidates':models,'limitation':'Historical validation only; no independent evaluation or deployment authorization.'}
    (out/'report.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
    with (out/'feedback_counts.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(['state','count']); w.writerows(sorted(counts.items()))
    with (out/'candidates.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=['name','baseline_accuracy','baseline_macro_f1','candidate_accuracy','candidate_macro_f1']); w.writeheader(); w.writerows(models)
    styles=getSampleStyleSheet(); story=[Paragraph('ISL Recognition | Research report',styles['Title']),Paragraph('Aribam Aditya Sharma · 2.0.0-alpha',styles['Normal']),Spacer(1,12),Paragraph(data['limitation'],styles['Normal']),Spacer(1,12),Paragraph('Historical validation: accuracy 90.52%; macro F1 90.60%.',styles['Normal']),Spacer(1,12),Table([['Feedback state','Count']]+[[k,str(v)] for k,v in sorted(counts.items())],style=[('BACKGROUND',(0,0),(-1,0),colors.HexColor('#DDD6EE')),('BOTTOMPADDING',(0,0),(-1,-1),8)]),Spacer(1,12),Paragraph('Verified candidate files: '+str(len(models)),styles['Normal'])]
    for m in models: story.append(Paragraph(f"Candidate {m['name'][10:18]}: accuracy {m['candidate_accuracy']:.2%}; macro F1 {m['candidate_macro_f1']:.2%}",styles['Normal']))
    SimpleDocTemplate(str(out/'report.pdf')).build(story)
    return out
