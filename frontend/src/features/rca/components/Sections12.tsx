import { AlertTriangle, X } from 'lucide-react';
import { useEffect, useState, type KeyboardEvent } from 'react';
import { useAppSelector } from '../../../app/hooks';
import { cx, inputClass, Pill } from '../../../components/primitives';
import { CATEGORY_LABELS, DISPOSITION_LABELS, EQUIPMENT_TAG, formatDate, UNITS } from '../labels';
import { selectS1, selectS2 } from '../selectors';
import { Field, Placeholder, SectionCard, useDiffSave, useHasAnalysis, useIsEditing } from './common';

export function Section1() {
  const s1 = useAppSelector(selectS1);
  const editing = useIsEditing('s1');
  const hasContent = useHasAnalysis('s1.');
  const save = useDiffSave();
  const [d, setD] = useState<any>({});
  const [tagInput, setTagInput] = useState('');

  useEffect(() => {
    if (editing && s1) {
      setD({ ...s1, qtyValue: s1.affected_quantity?.value ?? '', qtyUnit: s1.affected_quantity?.unit ?? 'kg', equipment_ids: [...(s1.equipment_ids ?? [])] });
      setTagInput('');
    }
  }, [editing]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!s1) return null;

  const addTag = () => {
    const tag = tagInput.trim().toUpperCase();
    if (tag && !d.equipment_ids.includes(tag)) setD({ ...d, equipment_ids: [...d.equipment_ids, tag] });
    setTagInput('');
  };
  const onTagKey = (e: KeyboardEvent) => {
    if (e.key === 'Enter' || e.key === ',') {
      e.preventDefault();
      addTag();
    }
  };

  const onSave = () => {
    const values: Record<string, unknown> = {};
    for (const k of ['deviation_ref', 'incident_source', 'occurrence_date', 'detection_date', 'api_name', 'pharmacopoeial_grade', 'batch_number', 'manufacturing_stage']) {
      values[`s1.${k}`] = d[k] || null;
    }
    values['s1.equipment_ids'] = d.equipment_ids;
    values['s1.affected_quantity'] = d.qtyValue === '' || d.qtyValue === null ? null : { value: Number(d.qtyValue), unit: d.qtyUnit };
    save(values);
  };

  const text = (key: string, label: string, required = false, mono = false, wide = false) => (
    <Field label={label} path={`s1.${key}`} required={required} empty={!(s1 as any)[key]} wide={wide}>
      {editing ? (
        <input aria-label={label} className={cx(inputClass, mono && 'font-mono')} value={d[key] ?? ''} onChange={(e) => setD({ ...d, [key]: e.target.value })} />
      ) : (
        <span className={mono ? 'font-mono' : ''}>{(s1 as any)[key]}</span>
      )}
    </Field>
  );
  const date = (key: string, label: string, required = false) => (
    <Field label={label} path={`s1.${key}`} required={required} empty={!(s1 as any)[key]}>
      {editing ? (
        <input type="date" aria-label={label} className={inputClass} value={d[key] ?? ''} onChange={(e) => setD({ ...d, [key]: e.target.value })} />
      ) : (
        formatDate((s1 as any)[key])
      )}
    </Field>
  );

  return (
    <SectionCard
      id="s1"
      number={1}
      title="API Batch & Process Context"
      stages={['intake']}
      hasContent={hasContent}
      onSave={onSave}
      preview={
        <>
          <Placeholder label="API molecule" text="Awaiting AI extraction…" />
          <Placeholder label="Batch / lot number" text="Awaiting AI extraction…" />
        </>
      }
    >
      <div className="grid gap-x-6 gap-y-4 sm:grid-cols-2">
        {text('deviation_ref', 'Deviation Ref #', true, true)}
        {text('incident_source', 'Incident source')}
        {date('occurrence_date', 'Date of occurrence', true)}
        {date('detection_date', 'Date of detection')}
        {text('api_name', 'API molecule', true)}
        {text('pharmacopoeial_grade', 'Pharmacopoeial grade')}
        {text('batch_number', 'Batch / lot number', true, true)}
        {text('manufacturing_stage', 'Stage / unit operation', true)}
        <Field label="Primary equipment / vessel tags" path="s1.equipment_ids" required empty={!s1.equipment_ids?.length}>
          {editing ? (
            <div>
              <div className="mb-1.5 flex flex-wrap gap-1">
                {(d.equipment_ids ?? []).map((t: string) => (
                  <span key={t} className="inline-flex items-center gap-1 rounded border border-slate-300 bg-slate-50 px-1.5 py-0.5 font-mono text-xs">
                    {t}
                    {!EQUIPMENT_TAG.test(t) && <AlertTriangle size={11} className="text-amber-700" aria-label="Unrecognized tag format" />}
                    <button type="button" aria-label={`Remove ${t}`} onClick={() => setD({ ...d, equipment_ids: d.equipment_ids.filter((x: string) => x !== t) })}>
                      <X size={11} aria-hidden />
                    </button>
                  </span>
                ))}
              </div>
              <input aria-label="Add equipment tag" placeholder="Add tag, then Enter" className={cx(inputClass, 'font-mono')} value={tagInput} onChange={(e) => setTagInput(e.target.value)} onKeyDown={onTagKey} onBlur={addTag} />
            </div>
          ) : (
            <span className="flex flex-wrap gap-1">
              {(s1.equipment_ids ?? []).map((t) => (
                <span key={t} className="rounded border border-slate-300 bg-slate-50 px-1.5 py-0.5 font-mono text-xs">{t}</span>
              ))}
            </span>
          )}
        </Field>
        <Field label="Affected quantity" path="s1.affected_quantity" empty={!s1.affected_quantity}>
          {editing ? (
            <div className="flex gap-2">
              <input type="number" min="0" aria-label="Affected quantity value" className={inputClass} value={d.qtyValue ?? ''} onChange={(e) => setD({ ...d, qtyValue: e.target.value })} />
              <select aria-label="Affected quantity unit" className={cx(inputClass, 'w-28')} value={d.qtyUnit ?? 'kg'} onChange={(e) => setD({ ...d, qtyUnit: e.target.value })}>
                {UNITS.map((u) => <option key={u}>{u}</option>)}
              </select>
            </div>
          ) : (
            s1.affected_quantity && `${s1.affected_quantity.value} ${s1.affected_quantity.unit}`
          )}
        </Field>
      </div>
    </SectionCard>
  );
}

const SEVERITY_TONE = { CRITICAL: 'red', MAJOR: 'amber', MINOR: 'slate' } as const;

export function Section2() {
  const s2 = useAppSelector(selectS2);
  const editing = useIsEditing('s2');
  const hasContent = useHasAnalysis('s2.');
  const save = useDiffSave();
  const [d, setD] = useState<any>({});

  useEffect(() => {
    if (editing && s2) {
      setD({
        ...s2,
        level: s2.severity?.level ?? 'MAJOR',
        rationale: s2.severity?.rationale ?? '',
        impact: { ...s2.impact_assessment },
        dispOption: s2.proposed_disposition?.option ?? '',
        dispRationale: s2.proposed_disposition?.rationale ?? '',
      });
    }
  }, [editing]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!s2) return null;

  const onSave = () => {
    const values: Record<string, unknown> = {
      's2.deviation_category': d.deviation_category || null,
      's2.severity': d.rationale ? { level: d.level, rationale: d.rationale } : s2.severity ?? null,
      's2.incident_summary': d.incident_summary || null,
      's2.immediate_containment': d.immediate_containment || null,
      's2.proposed_disposition': d.dispOption ? { option: d.dispOption, rationale: d.dispRationale } : null,
    };
    for (const k of ['other_batches', 'shared_equipment', 'product_quality', 'regulatory']) {
      values[`s2.impact_assessment.${k}`] = d.impact?.[k] || null;
    }
    save(values);
  };

  const area = (key: string, label: string, required = false) => (
    <Field label={label} path={`s2.${key}`} required={required} empty={!(s2 as any)[key]} wide>
      {editing ? (
        <textarea aria-label={label} rows={3} className={inputClass} value={d[key] ?? ''} onChange={(e) => setD({ ...d, [key]: e.target.value })} />
      ) : (
        <p className="whitespace-pre-wrap">{(s2 as any)[key]}</p>
      )}
    </Field>
  );
  const impact = (key: string, label: string) => (
    <Field label={label} path={`s2.impact_assessment.${key}`} empty={!(s2.impact_assessment as any)?.[key]}>
      {editing ? (
        <textarea aria-label={label} rows={2} className={inputClass} value={d.impact?.[key] ?? ''} onChange={(e) => setD({ ...d, impact: { ...d.impact, [key]: e.target.value } })} />
      ) : (
        (s2.impact_assessment as any)?.[key]
      )}
    </Field>
  );

  return (
    <SectionCard
      id="s2"
      number={2}
      title="Incident, Severity & Containment"
      stages={['intake']}
      hasContent={hasContent}
      onSave={onSave}
      preview={
        <>
          <Placeholder label="Deviation category" text="Awaiting AI classification…" />
          <Placeholder label="Severity" text="Awaiting AI assessment…" />
          <Placeholder label="Technical incident summary" text="AI will synthesize the incident into a formal QMS description…" tall wide />
        </>
      }
    >
      <div className="grid gap-x-6 gap-y-4 sm:grid-cols-2">
        <Field label="Deviation category" path="s2.deviation_category" required empty={!s2.deviation_category}>
          {editing ? (
            <select aria-label="Deviation category" className={inputClass} value={d.deviation_category ?? ''} onChange={(e) => setD({ ...d, deviation_category: e.target.value })}>
              <option value="">Select…</option>
              {Object.entries(CATEGORY_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          ) : (
            CATEGORY_LABELS[s2.deviation_category ?? ''] ?? s2.deviation_category
          )}
        </Field>
        <Field label="Severity (AI-suggested)" path="s2.severity" required empty={!s2.severity}>
          {editing ? (
            <div className="space-y-1.5">
              <select aria-label="Severity level" className={inputClass} value={d.level ?? 'MAJOR'} onChange={(e) => setD({ ...d, level: e.target.value })}>
                {['CRITICAL', 'MAJOR', 'MINOR'].map((l) => <option key={l}>{l}</option>)}
              </select>
              <textarea aria-label="Severity rationale" rows={2} placeholder="One-sentence rationale" className={inputClass} value={d.rationale ?? ''} onChange={(e) => setD({ ...d, rationale: e.target.value })} />
            </div>
          ) : (
            s2.severity && (
              <div>
                <Pill tone={SEVERITY_TONE[s2.severity.level as keyof typeof SEVERITY_TONE]}>{s2.severity.level}</Pill>
                <p className="mt-1 text-xs text-slate-700">{s2.severity.rationale}</p>
              </div>
            )
          )}
        </Field>
        {area('incident_summary', 'Technical incident summary', true)}
        {area('immediate_containment', 'Immediate containment', true)}
        {impact('other_batches', 'Impact: other batches')}
        {impact('shared_equipment', 'Impact: shared equipment')}
        {impact('product_quality', 'Impact: product quality')}
        {impact('regulatory', 'Impact: regulatory')}
        <Field label="Proposed batch disposition" path="s2.proposed_disposition" empty={!s2.proposed_disposition} wide>
          {editing ? (
            <div className="space-y-1.5">
              <select aria-label="Disposition" className={inputClass} value={d.dispOption ?? ''} onChange={(e) => setD({ ...d, dispOption: e.target.value })}>
                <option value="">None</option>
                {Object.entries(DISPOSITION_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
              </select>
              <input aria-label="Disposition rationale" className={inputClass} placeholder="Rationale" value={d.dispRationale ?? ''} onChange={(e) => setD({ ...d, dispRationale: e.target.value })} />
            </div>
          ) : (
            s2.proposed_disposition && (
              <div className="flex flex-wrap items-center gap-2">
                <Pill tone="slate">Proposed — QA decides</Pill>
                <span className="font-medium">{DISPOSITION_LABELS[s2.proposed_disposition.option]}</span>
                <span className="text-xs text-slate-700">{s2.proposed_disposition.rationale}</span>
              </div>
            )
          )}
        </Field>
      </div>
    </SectionCard>
  );
}
