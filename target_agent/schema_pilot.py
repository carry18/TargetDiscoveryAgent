"""Executable v0.2 contract pilot, not a production schema migration."""
import math


def validate(record, documents, trusted_actor='model'):
    errors=[]
    allowed={'id','kind','source_document_id','locator','target','context','intervention','endpoint','effect','design','status','hypothesis_relation','missing_fields'}
    if set(record)-allowed: errors.append('unknown_fields')
    for key in ['id','kind','source_document_id','locator','status','missing_fields']:
        if key not in record: errors.append('missing:'+key)
    source=documents.get(record.get('source_document_id'))
    if source is None: errors.append('unresolved_source')
    locator=record.get('locator',{})
    if not isinstance(locator,dict) or not locator.get('paragraph_id'): errors.append('missing_locator')
    elif source and locator['paragraph_id'] not in source['paragraphs']: errors.append('unresolved_locator')
    if record.get('status') not in ['incomplete','extracted','human_reviewed']: errors.append('invalid_status')
    if record.get('status')=='human_reviewed' and trusted_actor!='human': errors.append('human_review_requires_trusted_actor')
    if record.get('hypothesis_relation') not in (None,'unclear'): errors.append('assessment_requires_separate_hypothesis')
    effect=record.get('effect') or {}
    for k in ['p_value','adjusted_p_value']:
        value=effect.get(k)
        if value is not None and (type(value) not in (int,float) or not math.isfinite(value) or not 0<=value<=1): errors.append('invalid:'+k)
    low,high=effect.get('ci_lower'),effect.get('ci_upper')
    if low is not None and high is not None:
        if type(low) not in (int,float) or type(high) not in (int,float) or not math.isfinite(low) or not math.isfinite(high) or low>high: errors.append('invalid_ci')
    if record.get('kind')=='perturbation' and record.get('status')!='incomplete':
        design=record.get('design') or {}
        for k in ['controls','biological_n','replicate_unit']:
            if not design.get(k): errors.append('missing_design:'+k)
        if design.get('replicate_unit')=='cell': errors.append('cell_is_not_biological_replicate')
    return errors
