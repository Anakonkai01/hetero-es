import { useProduct } from '@heteroes/product-ui';
import { useSearchParams } from 'react-router';
import { useSession } from '../app/session';
import { PageHeader } from '../components/ui/PageHeader';
import { WorkerFleet } from '../components/workers/WorkerFleet';
import { FleetEnergy } from './FleetEnergy';
import { LabDevices } from './LabDevices';

export function MyWorkersPage() {
  const { t } = useProduct();
  const { workspace, session } = useSession();
  const [params, setParams] = useSearchParams();
  const views = [['mine', t('My devices')]];
  if (workspace) views.unshift(['fleet', t('Workspace GPU fleet')]);
  if (session?.user.platformAdmin) views.push(['approvals', t('Device approval')]);
  const view = views.find(([key]) => key === params.get('view'))?.[0] ?? views[0][0];
  return (
    <>
      <PageHeader
        title={t('GPU machines')}
        actions={
          view !== 'mine' && (
            <button className="btn pri" onClick={() => setParams({ view: 'mine' })}>
              + {t('Add GPU')}
            </button>
          )
        }
      />
      <nav className="section-switch" aria-label={t('GPU views')}>
        {views.map(([key, title]) => (
          <button key={key} type="button" aria-pressed={key === view} onClick={() => setParams({ view: key })}>
            {title}
          </button>
        ))}
      </nav>
      {view === 'fleet' ? (
        <>
          <WorkerFleet />
          <FleetEnergy />
        </>
      ) : (
        <LabDevices key={view} administration={view === 'approvals'} />
      )}
    </>
  );
}
