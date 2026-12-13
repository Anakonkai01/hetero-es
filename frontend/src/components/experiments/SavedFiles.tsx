import { useProduct } from '@heteroes/product-ui';
import { useState } from 'react';
import { downloadArtifact } from '../../api/client';
import { useArtifacts } from '../../hooks/useArtifacts';
import { formatBytes } from '../../lib/format';
import type { Experiment } from '../../types/experiment';
import { useQuery } from '@tanstack/react-query';
import { apiGet } from '../../api/client';
import { useScopeKey } from '../../app/session';

export function SavedFiles({ experiment: e }: { experiment: Experiment }) {
  const { t } = useProduct();
  const scope = useScopeKey();
  const points = useQuery({
    queryKey: ['recovery-points', e.experimentId, ...scope],
    enabled: e.recipeVersion === 3 && scope.every(Boolean),
    queryFn: () =>
      apiGet<{ generation: number; pointId: string; status: string }[]>(
        '/api/v1/experiments/' + e.experimentId + '/recovery-points',
      ),
    refetchInterval: 10000,
  });
  const artifacts = useArtifacts();
  const [error, setError] = useState('');
  const [downloading, setDownloading] = useState('');
  return (
    <section className="card">
      <div className="ch">
        <h2>{t('Saved files')}</h2>
      </div>
      <div className="cb">
        <p className="note" data-private-checkpoint>
          {t(
            'Export weights over LAN or Tailscale. From a public connection, continue in the notebook or export on a machine connected to the private lab network.',
          )}
        </p>
        {points.error && <p role="alert">{t('Could not load checkpoints')}</p>}
        {points.data?.map((point) => (
          <div className="demo-item" key={point.pointId}>
            <span>
              {t('Generation')} {point.generation + 1} · {t(point.status)}
            </span>
            {point.status === 'READY' && (
              <code>{'lab.run("' + e.experimentId + '").checkpoint("' + point.pointId + '")'}</code>
            )}
          </div>
        ))}
        {artifacts.isPending ? (
          <p>{t('Loading…')}</p>
        ) : artifacts.data && !artifacts.data.some((a) => a.experimentId === e.experimentId) ? (
          <p>{t('No saved model files yet')}</p>
        ) : null}
        <div className="recovery-strip">
          <span>
            {t('Checkpoint sync')}: <b>{t(e.cloudSync?.status ?? 'Not reported')}</b>
          </span>
          <small>
            {t('Last synced generation')}: {e.cloudSync?.lastCloudGeneration ?? '—'}
          </small>
        </div>
        {error && (
          <p role="alert" className="note err">
            {error}
          </p>
        )}
        {artifacts.isError && (
          <p className="note err" role="alert">
            {t('Artifact list unavailable')}
          </p>
        )}
        {artifacts.data
          ?.filter((a) => a.experimentId === e.experimentId)
          .map((a) => (
            <div className="demo-item" key={a.artifactId}>
              <span>
                {a.name}
                <small className="hint">
                  {' '}
                  · {formatBytes(a.sizeBytes)} · {t(a.status)}
                </small>
              </span>
              <button
                className="btn"
                disabled={!!downloading || a.status !== 'READY'}
                onClick={() => {
                  setError('');
                  setDownloading(a.artifactId);
                  void downloadArtifact(a.artifactId, a.name)
                    .catch((err: Error) =>
                      setError(
                        a.type === 'CHECKPOINT'
                          ? t('Checkpoint download failed. Check private network access and permissions.')
                          : err.message,
                      ),
                    )
                    .finally(() => setDownloading(''));
                }}
              >
                {t(downloading === a.artifactId ? 'Downloading…' : 'Download')}
              </button>
            </div>
          ))}
        <p className="hint">
          {t('Raw FP16 checkpoints need the original model. Use run.derive_model to create a model directory.')}
        </p>
      </div>
    </section>
  );
}
