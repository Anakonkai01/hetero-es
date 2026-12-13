import { useProduct } from '@heteroes/product-ui';
import { Link } from 'react-router';
import { formatDateTime } from '../../lib/format';
import { EXPERIMENT_STATUS } from '../../lib/labels';
import type { Experiment } from '../../types/experiment';
import { Badge } from '../ui/Badge';
import { CurrentGenerationProgress } from './CurrentGenerationProgress';

interface ExperimentTableProps {
  experiments: Experiment[];
  picked: string[];
  onPick: (id: string) => void;
}

export function ExperimentTable({ experiments, picked, onPick }: ExperimentTableProps) {
  const { t } = useProduct();
  return (
    <div className="run-list" role="table" aria-label={t('Experiments')}>
      <div className="run-line run-head" role="row">
        {['Experiment', 'Status', 'Progress', 'Created'].map((title) => (
          <div key={title} role="columnheader">
            {t(title)}
          </div>
        ))}
      </div>
      {experiments.map((e) => (
        <div role="row" className="run-line" key={e.experimentId}>
          <div className="run-identity" role="cell">
            <label className="compare-pick">
              <input
                type="checkbox"
                aria-label={t('Select for comparison') + ' · ' + e.name}
                disabled={!picked.includes(e.experimentId) && picked.length >= 5}
                checked={picked.includes(e.experimentId)}
                onChange={() => onPick(e.experimentId)}
              />
            </label>
            <div>
              <Link className="run-name" to={'/experiments/' + e.experimentId}>
                {e.name}
              </Link>
              <small>{e.modelName}</small>
            </div>
          </div>
          <div role="cell">
            <Badge info={EXPERIMENT_STATUS[e.status]} />
            {e.cancelRequested && e.status === 'RUNNING' && <small>{t('Cancel requested')}</small>}
          </div>
          <div role="cell">
            <CurrentGenerationProgress experiment={e} />
          </div>
          <div role="cell" className="mut">
            {formatDateTime(e.createdAt)}
          </div>
        </div>
      ))}
    </div>
  );
}
