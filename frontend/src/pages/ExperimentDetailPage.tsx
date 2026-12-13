import { EXPERIMENT_STATUS } from '../lib/labels';
import { GenerationResults } from '../components/experiments/GenerationResults';
import { SavedFiles } from '../components/experiments/SavedFiles';
import { useProduct } from '@heteroes/product-ui';
import { useState } from 'react';
import { Link, useParams, useSearchParams } from 'react-router';
import { isNotFoundError, isServerError } from '../api/client';
import { useAppState } from '../app/appState';
import { EmptyState } from '../components/common/EmptyState';
import { ErrorState } from '../components/common/ErrorState';
import { ObjectNotFound } from '../components/common/ObjectNotFound';
import { QueryState } from '../components/common/QueryState';
import { EventRows } from '../components/events/EventRows';
import { CancelDialog } from '../components/experiments/CancelDialog';
import { ExperimentControls } from '../components/experiments/ExperimentControls';
import { ExperimentResults } from '../components/experiments/ExperimentResults';
import { RunActions } from '../components/experiments/RunActions';
import { ExperimentLive } from '../components/live/ExperimentLive';
import { Badge } from '../components/ui/Badge';
import { Breadcrumbs } from '../components/ui/Breadcrumbs';
import { CopyButton } from '../components/ui/CopyButton';
import { KeyValue } from '../components/ui/KeyValue';
import { UsageFacts } from '../components/experiments/UsageFacts';
import { PageHeader, PageHeaderMeta } from '../components/ui/PageHeader';
import { useEvents } from '../hooks/useEvents';
import { useExperiment } from '../hooks/useExperiment';
import { useGenerations } from '../hooks/useGenerations';
import { deviceNotice, fillTemplate } from '../lib/eventText';
import { formatDateTime, formatOptionalDateTime, shortId } from '../lib/format';
const tabs = [
  { id: 'monitor', label: 'Monitor' },
  { id: 'results', label: 'Results' },
  { id: 'details', label: 'Details' },
];
export function ExperimentDetailPage() {
  const { t } = useProduct();
  const { experimentId = '' } = useParams();
  const { retryRegion } = useAppState();
  const [params, setParams] = useSearchParams();
  const tab = tabs.find((item) => item.id === params.get('tab'))?.id ?? 'monitor';
  const [cancelOpen, setCancelOpen] = useState(false);
  const experimentQuery = useExperiment(experimentId);
  const generationsQuery = useGenerations(experimentId);
  const eventsQuery = useEvents(experimentId);
  if (isNotFoundError(experimentQuery.error)) {
    return <ObjectNotFound backTo="/experiments" backLabel="Back to Experiments" />;
  }
  const experiment = experimentQuery.data;
  const generations = generationsQuery.data ?? [];
  const events = (eventsQuery.data ?? []).filter((e) => e.experimentId === experimentId);
  const currentGeneration = generations.find((g) => g.generationId === experiment?.currentGenerationId);
  const eventsFailed = eventsQuery.isError && isServerError(eventsQuery.error);
  const notice = experiment ? deviceNotice(experiment.status, events) : null;
  return (
    <QueryState
      isPending={experimentQuery.isPending}
      isError={experimentQuery.isError}
      hasData={Boolean(experiment)}
      title={t('Could not load the experiment')}
    >
      {experiment && (
        <>
          <Breadcrumbs
            crumbs={[
              { label: t('Experiments'), to: '/experiments' },
              { label: experiment.name, title: experiment.experimentId },
            ]}
          />

          <PageHeader
            title={experiment.name}
            meta={
              <>
                <PageHeaderMeta>
                  <Badge info={EXPERIMENT_STATUS[experiment.status]} />
                  <span className="mono tech" title={experiment.experimentId}>
                    {shortId(experiment.experimentId)}
                  </span>
                  <span className="tech">
                    <CopyButton value={experiment.experimentId} subject="experiment" />
                  </span>
                  <span>
                    {experiment.modelName}{' '}
                    <span className="tech">
                      ·{' '}
                      <span className="mono" title={experiment.modelVersion}>
                        {shortId(experiment.modelVersion)}
                      </span>
                    </span>
                  </span>
                </PageHeaderMeta>
                {experiment.cancelRequested && experiment.status === 'RUNNING' && (
                  <p style={{ margin: '6px 0 0' }}>
                    <Badge tone="warn" label={t('Cancel request received')} />{' '}
                    <span className="hint">
                      {t('The official status stays')} {EXPERIMENT_STATUS[experiment.status].label}{' '}
                      {t('until the coordinator confirms.')}
                    </span>
                  </p>
                )}
              </>
            }
            actions={
              <>
                {!experiment.maxGenerations &&
                  ['RUNNING', 'QUEUED'].includes(experiment.status) &&
                  !experiment.cancelRequested && (
                    <button type="button" className="btn dng" onClick={() => setCancelOpen(true)}>
                      {t('Request cancel')}
                    </button>
                  )}
              </>
            }
          />

          <RunActions
            experiment={experiment}
            generations={generations}
            chart={() => document.querySelector<SVGSVGElement>('svg.reward-chart')}
          />

          <ExperimentControls key={`${experiment.experimentId}:${experiment.status}`} experiment={experiment} />

          {notice && (
            <p className={`note ${notice.tone === 'err' ? 'err' : 'warn'}`} role="status">
              {fillTemplate(t(notice.template), notice.params)}
              <span className="hint"> · {formatDateTime(notice.timestamp)}</span>
            </p>
          )}

          <div role="tablist" className="tabs" aria-label={t('Experiment sections')}>
            {tabs.map((item) => (
              <button
                key={item.id}
                type="button"
                role="tab"
                className={tab === item.id ? 'tab on' : 'tab'}
                aria-selected={tab === item.id}
                onClick={() => setParams({ tab: item.id })}
              >
                {t(item.label)}
              </button>
            ))}
          </div>

          {tab === 'monitor' && (
            <>
              <ExperimentResults experiment={experiment} />
              <ExperimentLive experimentId={experiment.experimentId} status={experiment.status} />
            </>
          )}
          {tab === 'results' && (
            <>
              {experiment.monitoringPartial && (
                <p className="note">
                  {t(
                    'Candidate details are limited to recent generations. Generation summaries cover the recorded run.',
                  )}
                </p>
              )}
              {generationsQuery.error ? (
                <p role="alert">{generationsQuery.error.message}</p>
              ) : generationsQuery.isPending ? (
                <p>{t('Loading…')}</p>
              ) : (
                <GenerationResults generations={generations} events={events} />
              )}
              <SavedFiles experiment={experiment} />
            </>
          )}
          {tab === 'details' && (
            <>
              <section className="card" aria-label={t('Summary')}>
                <div className="cb" style={{ paddingTop: 20 }}>
                  <dl className="kv">
                    <UsageFacts value={experiment.usageSummary} />
                    <KeyValue label={t('Scheduling policy')} mono>
                      {experiment.schedulerPolicy}
                    </KeyValue>
                    <KeyValue label={t('Sync mode')} mono>
                      {experiment.syncMode}
                    </KeyValue>
                    <KeyValue label={t('Created')}>{formatDateTime(experiment.createdAt)}</KeyValue>
                    <KeyValue label={t('Started')}>
                      {formatOptionalDateTime(experiment.startedAt, t('Not available yet'))}
                    </KeyValue>
                    <KeyValue label={t('Ended')}>
                      {formatOptionalDateTime(experiment.completedAt, t('Not ended'))}
                    </KeyValue>
                    <KeyValue label={t('Current generation')}>
                      {currentGeneration ? (
                        <Link className="link mono" to={`/experiments/${experimentId}?tab=results`}>
                          {shortId(currentGeneration.generationId)}
                        </Link>
                      ) : (
                        <span className="mut">{t('Not available yet')}</span>
                      )}
                    </KeyValue>
                  </dl>
                </div>
              </section>

              <section className="card" aria-label={t('Configuration')}>
                <div className="ch">
                  <h2>{t('Experiment configuration')}</h2>
                  <small>{t('Read-only. Training configuration is fixed after submission.')}</small>
                </div>
                <div className="cb">
                  <dl className="kv">
                    <KeyValue label={t('Model')}>{experiment.modelName}</KeyValue>
                    <KeyValue label={t('Datasets')} mono>
                      {experiment.datasetIds?.join(', ') || '—'}
                    </KeyValue>
                    {experiment.continueFrom && (
                      <KeyValue label={t('Source checkpoint')}>
                        <Link to={`/experiments/${experiment.continueFrom.runId}`}>
                          {t('Generation')} {experiment.continueFrom.generation + 1}
                        </Link>
                        {experiment.continueFrom.parentWeightsSha256 && (
                          <span className="mono tech" title={experiment.continueFrom.parentWeightsSha256}>
                            {' · '}
                            {shortId(experiment.continueFrom.parentWeightsSha256)}
                          </span>
                        )}
                      </KeyValue>
                    )}
                    <KeyValue label={t('Task')}>{experiment.task}</KeyValue>
                    {experiment.recipeVersion === 3 && (
                      <>
                        <KeyValue label={t('Weight space')}>{experiment.weightSpace?.kind}</KeyValue>
                        <KeyValue label={t('Declarative scorer')}>
                          {experiment.scorer?.name}@{experiment.scorer?.version}
                        </KeyValue>
                        <KeyValue label={t('Antithetic sampling')}>{t(experiment.antithetic ? 'ON' : 'OFF')}</KeyValue>
                        <KeyValue label={t('Coefficient rule')}>{experiment.coefficientRule}</KeyValue>
                      </>
                    )}
                    <KeyValue label={t('Maximum generations')}>
                      {experiment.maxGenerations ?? 'Legacy fixture'}
                    </KeyValue>
                    {(experiment.recipeVersion ?? 1) === 1 && (
                      <KeyValue label={t('Built-in workload')}>{experiment.task}</KeyValue>
                    )}
                    <KeyValue label={t('Candidates per generation')} mono>
                      {experiment.candidatesPerGeneration}
                    </KeyValue>
                    <KeyValue label={t('Scheduling policy')} mono>
                      {experiment.schedulerPolicy}
                    </KeyValue>
                    <KeyValue label={t('Sync mode')} mono>
                      {experiment.syncMode}
                    </KeyValue>
                    <KeyValue label={t('Base seed')} mono>
                      {experiment.baseSeed ?? 'Derived from run ID, generation and candidate index'}
                    </KeyValue>
                    <KeyValue label={t('Config hash')} mono>
                      {experiment.configHash}
                    </KeyValue>
                  </dl>
                </div>
              </section>

              <section className="card" aria-label={t('Experiment events')}>
                <div className="ch">
                  <h2>{t('Events for this experiment')}</h2>
                </div>
                {experiment.maxGenerations && (
                  <div className="cb demo-form">
                    <p>
                      {t('Canonical runtime')} · {experiment.status}
                    </p>
                    <p>
                      {experiment.completedGenerations ?? 0} {t('generations committed · Model')}
                      {experiment.modelVersion}
                    </p>
                    {experiment.checkpointSavedAt && (
                      <p>
                        {t('Generation state saved at')}
                        {formatDateTime(experiment.checkpointSavedAt)}
                      </p>
                    )}
                    {experiment.cancelRequested && <p>{t('Cancellation requested; waiting for confirmation.')}</p>}
                  </div>
                )}
                {eventsFailed ? (
                  <ErrorState
                    title={t('Could not load events')}
                    message="The other tabs of this experiment are still readable."
                    onRetry={retryRegion}
                    retryLabel="Retry this region"
                  />
                ) : events.length === 0 ? (
                  <EmptyState title={t('No events for this experiment yet')} />
                ) : (
                  <EventRows events={events} label={t('Experiment events')} />
                )}
              </section>
            </>
          )}

          {cancelOpen && <CancelDialog experiment={experiment} onClose={() => setCancelOpen(false)} />}
        </>
      )}
    </QueryState>
  );
}
