import { useProduct } from '@heteroes/product-ui';
import { useGenerations } from '../../hooks/useGenerations';
import { auditOutcomeLines } from '../../lib/auditOutcomes';
import { fillTemplate } from '../../lib/eventText';
import type { Experiment } from '../../types/experiment';
import { RewardChart } from './RewardChart';
export function RuntimeResults({ experiment: e }: { experiment: Experiment }) {
  const { t } = useProduct();
  const generations = useGenerations(e.experimentId);
  const gs = generations.data ?? [];
  const selected = gs.find((g) => g.generationId === e.currentGenerationId) ?? gs.at(-1);
  const mean = gs.filter((g) => g.rewardMean !== undefined).at(-1)?.rewardMean;
  const bests = gs.flatMap((g) => (g.rewardBest === undefined ? [] : [g.rewardBest]));
  return (
    <section className="card">
      <div className="ch">
        <h2>{t('Experiment progress')}</h2>
        <small>{t('Accepted runtime results')}</small>
      </div>
      <div className="cb">
        <dl className="detail-summary">
          <div>
            <dt>{t('Completed generations')}</dt>
            <dd>
              {e.completedGenerations ?? 0} <small>/ {e.maxGenerations ?? '—'}</small>
            </dd>
          </div>
          <div>
            <dt>{t('Current accepted candidates')}</dt>
            <dd>
              {selected?.committedCandidateCount ?? e.committedCandidateCount ?? 0}{' '}
              <small>/ {selected?.candidateCount ?? e.candidatesPerGeneration}</small>
            </dd>
          </div>
          <div>
            <dt>{t('Latest mean reward')}</dt>
            <dd>{mean?.toFixed(4) ?? '—'}</dd>
          </div>
          <div>
            <dt>{t('Best candidate reward')}</dt>
            <dd>{bests.length ? Math.max(...bests).toFixed(4) : '—'}</dd>
          </div>
        </dl>
        {e.auditSummary && (
          <p className={e.auditSummary.mismatches ? 'note err' : e.auditSummary.incomplete ? 'note warn' : 'note'}>
            {t('Audits completed')}: {e.auditSummary.completed}
            {e.auditSummary.selected != null ? ` / ${e.auditSummary.selected} ${t('chosen')}` : ''}
            {e.auditSummary.incomplete ? ` · ${t('Audits not completed')}: ${e.auditSummary.incomplete}` : ''} ·{' '}
            {t('Audit mismatches')}: {e.auditSummary.mismatches} · {t('Quarantined workers')}:{' '}
            {e.auditSummary.quarantinedWorkers
              .map((worker) => e.workerIdentities?.[worker.worker_id]?.name ?? worker.worker_id)
              .join(', ') || '0'}
            {e.auditSummary.selectionComplete === false && (
              <>
                <br />
                {t('Audit selection history is incomplete; the completed count is verified.')}
              </>
            )}
          </p>
        )}
        {e.auditSummary?.outcomes &&
          auditOutcomeLines(
            e.auditSummary.outcomes,
            Object.fromEntries(Object.entries(e.workerIdentities ?? {}).map(([id, worker]) => [id, worker.name])),
          ).map((line) => (
            <p
              key={line.segments[0].template}
              className={line.tone === 'info' ? 'note' : `note ${line.tone}`}
              data-audit-outcome={line.tone}
              role={line.tone === 'err' ? 'alert' : undefined}
            >
              {line.segments.map((segment) => fillTemplate(t(segment.template), segment.params)).join(' · ')}
            </p>
          ))}
        {generations.isError && (
          <p className="note err" role="alert">
            {t('Generation history unavailable')}
          </p>
        )}
        <div className="chart-wrap">
          <div className="section-title">
            <h2>{t('Reward by generation')}</h2>
            <span className="hint">{e.task}</span>
          </div>
          <RewardChart generations={gs} />
        </div>
        <p className="info-caption">
          {e.recipeVersion === 3
            ? `${t('Best validation reward')}: ${e.validationScore != null ? e.validationScore.toFixed(4) : '—'} · ${t('Test reward')}: ${e.studyMetrics?.testLocked !== false ? t('Locked') : e.testScore != null ? e.testScore.toFixed(4) : '—'} · ${t('Weight space')}: ${e.weightSpace?.kind}`
            : e.recipeVersion === 2
              ? `${t('Best validation accuracy')}: ${e.validationScore != null ? e.validationScore.toFixed(4) : '—'} · ${t('Test accuracy')}: ${e.studyMetrics?.testLocked !== false ? t('Locked') : e.testScore != null ? e.testScore.toFixed(4) : '—'} · ${t('Export reload')}: ${e.studyMetrics?.independentReloadPassed ? t('Verified') : t('Pending')}`
              : t(
                  'Validation and test scores are unavailable: this run evaluates candidate rewards on the selected built-in workload.',
                )}
        </p>
        {e.recipeVersion === 3 && e.studyMetrics?.validation?.length ? (
          <div className="scroll">
            <table className="inspector-table">
              <thead>
                <tr>
                  <th>{t('Generation')}</th>
                  <th>{t('Validation reward')}</th>
                </tr>
              </thead>
              <tbody>
                {e.studyMetrics.validation.map((row) => (
                  <tr key={row.generation}>
                    <td>{row.generation < 0 ? t('Initial checkpoint') : row.generation}</td>
                    <td>{row.meanReward.toFixed(4)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : null}
      </div>
    </section>
  );
}
