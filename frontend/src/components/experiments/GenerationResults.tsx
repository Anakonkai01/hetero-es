import { useProduct } from '@heteroes/product-ui';
import { useState } from 'react';
import { Link } from 'react-router';
import { useCandidates } from '../../hooks/useCandidates';
import { useAttempt } from '../../hooks/useAttempt';
import { formatDateTime, formatReward } from '../../lib/format';
import { UsageFacts } from './UsageFacts';
import { EventRows } from '../events/EventRows';
import { KeyValue } from '../ui/KeyValue';
import type { Candidate } from '../../types/candidate';
import type { Generation } from '../../types/generation';
import type { SystemEvent } from '../../types/event';

export function GenerationResults({ generations, events }: { generations: Generation[]; events: SystemEvent[] }) {
  const { t } = useProduct();
  const [selected, setSelected] = useState('');
  const rows = useCandidates(selected || undefined);
  return (
    <section className="card">
      <div className="ch">
        <h2>{t('Generations')}</h2>
        <small>{t('Select a generation to see its candidates.')}</small>
      </div>
      {!generations.length && <p className="cb">{t('No generations yet')}</p>}
      {generations.map((g, index) => {
        const open = selected === g.generationId;
        return (
          <details key={g.generationId} className="generation-row" open={open}>
            <summary
              onClick={(event) => {
                event.preventDefault();
                setSelected(open ? '' : g.generationId);
              }}
            >
              <strong>
                {t('Generation')} {Number(g.generationId.match(/\.g(\d+)$/)?.[1] ?? index) + 1}
              </strong>
              <span>
                {t(g.status)} · {g.committedCandidateCount}/{g.candidateCount}
              </span>
              <span>
                {t('Mean reward')} <b>{formatReward(g.rewardMean)}</b>
              </span>
              <span>
                {t('Best reward')} <b>{formatReward(g.rewardBest)}</b>
              </span>
            </summary>
            {open && (
              <div className="cb">
                <p className="hint">
                  {formatDateTime(g.startedAt)} · {t('Model version')} <code>{g.modelVersion}</code>
                </p>
                <dl className="kv">
                  <UsageFacts value={g.usage} />
                </dl>
                {rows.isPending ? (
                  <p role="status">{t('Loading…')}</p>
                ) : rows.isError ? (
                  <p role="alert">{rows.error.message}</p>
                ) : rows.data.length === 0 ? (
                  <p>{t('No candidates recorded for this generation.')}</p>
                ) : (
                  rows.data.map((c, i) => <CandidateRow key={c.candidateId} item={c} index={i} events={events} />)
                )}
              </div>
            )}
          </details>
        );
      })}
    </section>
  );
}
function CandidateRow({ item: c, index, events }: { item: Candidate; index: number; events: SystemEvent[] }) {
  const { t } = useProduct();
  const [open, setOpen] = useState(false);
  const attempt = useAttempt(open ? c.attemptId : undefined);
  const related = open ? events.filter((e) => e.candidateId === c.candidateId) : [];
  return (
    <details className="candidate-row" onToggle={(event) => setOpen(event.currentTarget.open)}>
      <summary>
        <strong>
          {t('Candidate')} {index + 1}
        </strong>
        <span>{c.workerId ?? '—'}</span>
        <span>{t(c.status)}</span>
        <span>
          {t('Reward')} <b>{formatReward(c.reward)}</b>
        </span>
      </summary>
      {open && (
        <>
          <dl className="kv">
            <KeyValue label={t('Seed')} mono>
              {c.seed}
            </KeyValue>
            <KeyValue label={t('Candidate ID')} mono>
              {c.candidateId}
            </KeyValue>
            <KeyValue label={t('GPU')}>
              {c.workerId ? (
                <Link className="link" to={'/workers/' + encodeURIComponent(c.workerId)}>
                  {c.workerId}
                </Link>
              ) : (
                '—'
              )}
            </KeyValue>
            <KeyValue label={t('Attempt')} mono>
              {c.attemptId ?? '—'} ·{' '}
              {attempt.error ? attempt.error.message : attempt.data ? t(attempt.data.status) : '—'}
            </KeyValue>
            {attempt.data?.errorType && <KeyValue label={t('Error')}>{attempt.data.errorType}</KeyValue>}
            <KeyValue label={t('Batch IDs')} mono>
              {c.batchIds?.join(', ') || '—'}
            </KeyValue>
            <KeyValue label={t('Generation configuration')} mono>
              {c.generationConfigHash}
            </KeyValue>
            <KeyValue label={t('Noise recipe')} mono>
              {c.noiseRecipeHash}
            </KeyValue>
            {c.leaseDeadline && <KeyValue label={t('Lease deadline')}>{formatDateTime(c.leaseDeadline)}</KeyValue>}
            <UsageFacts value={c.usage} />
          </dl>
          {!!related.length && <EventRows events={related} label={t('Experiment events')} />}
        </>
      )}
    </details>
  );
}
