import { useProduct } from '@heteroes/product-ui';
import { Link, useSearchParams } from 'react-router';
import { PageHeader } from '../components/ui/PageHeader';
import {
  LabAccountApprovals,
  LabPlatformActivity,
  LabRecoveryPanel,
  LabServiceReservations,
  DispatchControl,
} from './LabOperationsSections';
import { useLabOperations } from './useLabOperations';

export function LabOperationsPage() {
  const { t } = useProduct();
  const [params, setParams] = useSearchParams();
  const state = useLabOperations();
  if (!state.allowed) return <p role="alert">{t('Platform administrator permission required.')}</p>;
  const views = [
    ['accounts', t('Accounts')],
    ['operations', t('Operations')],
    ['backup', t('Backups')],
    ['activity', t('Platform activity')],
  ];
  const view = views.find(([key]) => key === params.get('view'))?.[0] ?? 'accounts';
  return (
    <>
      <PageHeader
        title={t('Administration')}
        actions={
          <Link to="/workers?view=approvals" className="btn">
            {t('Device approval')} →
          </Link>
        }
      />
      {state.action.error && (
        <p className="note err" role="alert">
          {state.action.error.message}
        </p>
      )}
      {state.ops.data?.dispatchHeld && view !== 'operations' && (
        <div className="note warn">
          {t('The queue is on hold. New experiments cannot start.')}{' '}
          <Link className="link" to="/operations?view=operations">
            {t('Review queue')} →
          </Link>
        </div>
      )}
      <nav className="section-switch" aria-label={t('Administration')}>
        {views.map(([key, title]) => (
          <button key={key} aria-pressed={view === key} type="button" onClick={() => setParams({ view: key })}>
            {title}
          </button>
        ))}
      </nav>
      {view === 'accounts' && <LabAccountApprovals state={state} />}
      {view === 'operations' && (
        <>
          <DispatchControl state={state} />
          <LabServiceReservations state={state} />
        </>
      )}
      {view === 'backup' && <LabRecoveryPanel state={state} />}
      {view === 'activity' && <LabPlatformActivity state={state} />}
    </>
  );
}
