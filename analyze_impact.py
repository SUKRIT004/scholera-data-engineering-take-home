"""Independent CSV-based grading and counterfactual analysis; never writes source data."""
import csv
from pathlib import Path
from collections import defaultdict
from datetime import datetime
from fractions import Fraction as F
from math import ceil

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data' if (ROOT / 'data').exists() else ROOT
AS_OF = datetime(2026,11,20,12)
WEIGHTS = {'quiz': F(3,10), 'assignment': F(4,10), 'midterm': F(3,10)}
def read(name, folder=DATA):
    with (folder / (name+'.csv')).open(newline='', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))
def dt(s): return datetime.fromisoformat(s)
active = sorted(r['student_id'] for r in read('enrollments') if r['status']=='active')
assessments = read('assessments')
questions = {r['question_id']:r for r in read('questions')}
responses = defaultdict(list)
for r in read('responses'):
    if dt(r['submitted_at']) <= AS_OF:
        responses[r['student_id'],r['question_id']].append(r)
assignments = {(r['student_id'],r['assessment_id']):r for r in read('assignment_submissions') if dt(r['submitted_at']) <= AS_OF}

def calculate(student, scenario='baseline'):
    items = []
    for a in assessments:
        aid, cat, possible = a['assessment_id'], a['category'], F(a['points_possible'])
        due = dt(a['due_at'])
        if cat == 'assignment':
            r = assignments.get((student,aid))
            rows = [r] if r else []
        else:
            rows = []
            for qid,q in questions.items():
                if q['assessment_id'] != aid: continue
                versions = responses.get((student,qid),[])
                eligible = [r for r in versions if not r['graded_at'] or dt(r['graded_at']) <= AS_OF]
                if eligible:
                    eligible.sort(key=lambda r:(r['graded_at'],r['response_id']))
                    rows.extend(eligible if scenario=='duplicate_scores' else [eligible[-1]])
                elif versions:
                    rows.append(dict(versions[0],score='',graded_at=''))
        if not rows:
            if due >= AS_OF or scenario=='exclude_missing': continue
            score = F(0)
        elif any(not r['score'] or not r['graded_at'] or dt(r['graded_at']) > AS_OF for r in rows):
            if scenario != 'pending_zero': continue
            score = F(0)
        else:
            score = sum((F(2 if r['answer']=='C' else 0) if scenario=='key_C' and r.get('question_id')=='quiz3_q4' else F(r['score']) for r in rows), F(0))
            days = max(0,ceil((max(dt(r['submitted_at']) for r in rows)-due).total_seconds()/86400))
            if scenario!='no_penalty': score = max(F(0),score-possible*min(F(days,10),F(1,2)))
        items.append((aid,cat,score,possible))
    quizzes = [i for i in items if i[1]=='quiz']
    if scenario!='no_drop' and len(quizzes)>=2:
        items.remove(min(quizzes,key=lambda i:(i[2]/i[3],i[0])))
    weighted = total = F(0)
    for cat,w in WEIGHTS.items():
        subset = [i for i in items if i[1]==cat]
        if subset:
            weighted += w*sum(i[2] for i in subset)/sum(i[3] for i in subset)
            total += w
    return 100*weighted/total

def main():
    baseline = {s:calculate(s) for s in active}
    official = {r['student_id']:F(r['grade']) for r in read('grades',ROOT)}
    assert set(official)==set(baseline)
    assert all(abs(baseline[s]-official[s])<=F(1,200) for s in active)
    print(f'Independent source calculation: {len(active)}/{len(active)} grades match within 0.005 pp')
    for scenario in ['duplicate_scores','key_C','no_penalty','pending_zero','exclude_missing','no_drop']:
        changes = {s:calculate(s,scenario)-baseline[s] for s in active}
        affected = {s:d for s,d in changes.items() if d}
        print(f'\n{scenario}: affected={len(affected)}, mean signed change={float(sum(changes.values())/len(active)):+.4f} pp')
        for s,d in sorted(affected.items(),key=lambda x:(-abs(x[1]),x[0])):
            print(f'  {s}: {float(d):+.4f} pp')
if __name__=='__main__': main()
