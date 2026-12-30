"""Transparent lexical baselines; not validated predictors of hiring suitability."""
import json
import re
import math
from collections import Counter
from .ai_services import semantic_match, assessment_advice

def tokens(text):
    return re.findall('[a-z0-9]+', (text or '').lower())

def cosine(a, b):
    a, b = (Counter(tokens(a)), Counter(tokens(b)))
    denom = math.sqrt(sum((v * v for v in a.values())) * sum((v * v for v in b.values())))
    return sum((v * b[k] for k, v in a.items())) / denom if denom else 0.0

def matches(skill, text):
    for part in re.split('\\bor\\b|/', re.sub('\\([^)]*\\)', '', skill), flags=re.I):
        words = tokens(part)
        if words and all((w in set(tokens(text)) for w in words)):
            return True
    return False

def screen(job, resume, experience):
    must = json.loads(job['must_have'] or '[]')
    nice = json.loads(job['nice_to_have'] or '[]')
    hit = [s for s in must if matches(s, resume)]
    bonus = [s for s in nice if matches(s, resume)]
    required = job['experience_years'] or 0
    ratio = min(1, max(0, experience or 0) / required) if required else 1
    score = round(70 * (len(hit) / len(must) if must else 1) + 15 * (len(bonus) / len(nice) if nice else 1) + 15 * ratio, 2)
    semantic = semantic_match(resume, ' '.join(must + nice))
    return (
        score,
         {'semantic_similarity': semantic, 'semantic_method': 'local embeddings (advisory)' if semantic is not None else 'unavailable', 'matched_required': hit, 'missing_required': [s for s in must if s not in hit], 'matched_optional': bonus, 'experience_ratio': ratio, 'method': 'lexical skill coverage; education excluded from automatic scoring'}
    )

def evaluate(question, answer):
    rubric = json.loads(question['rubric'] or '{}')
    criteria = rubric.get('score_5', [])
    hits = [c for c in criteria if cosine(c, answer) >= 0.25]
    similarity = cosine(question['reference_answer'], answer)
    coverage = len(hits) / len(criteria) if criteria else similarity
    score = round(100 * (0.65 * similarity + 0.35 * coverage), 2)
    justification = 'Lexical reference similarity and rubric overlap; requires human review.'
    advice = assessment_advice(question, answer)
    if advice is not None:
        justification += f" Local LLM advisory score: {advice['score']}/100. {advice['feedback']}"
    return (score, None, json.dumps(hits), justification)

def finalize(db, assessment_id):
    row = db.execute(
        'SELECT a.*, j.resume_weight,j.qa_weight,j.pass_threshold,s.total_questions FROM assessments s JOIN applications a ON a.id=s.application_id JOIN job_descriptions j ON j.id=a.job_id WHERE s.id=?',
         (assessment_id,)
    ).fetchone()
    answers = db.execute('SELECT score FROM assessment_answers WHERE assessment_id=?', (assessment_id,)).fetchall()
    qa = round(sum((x['score'] or 0 for x in answers)) / max(1, row['total_questions']), 2)
    rw, qw = (row['resume_weight'] or 0, row['qa_weight'] or 0)
    combined = round(((row['resume_score'] or 0) * rw + qa * qw) / (rw + qw), 2) if rw + qw and row['resume_score'] is not None else None
    band = 'REVIEW_REQUIRED'
    db.execute(
        'UPDATE applications SET qa_score=?,assessment_passed=?,combined_score=?,result_band=? WHERE id=?',
         (qa, int(qa >= row['pass_threshold']), combined, band, row['id'])
    )
    return {'qa_score': qa, 'combined_score': combined, 'result_band': band}
