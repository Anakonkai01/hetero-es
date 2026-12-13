import { useProduct } from '@heteroes/product-ui';
import { Link } from 'react-router';
import { useSession } from '../app/session';
import { useAudit } from '../hooks/useAccess';
import { LabMembership } from './LabMembership';
export function WorkspacePage() {
  const { t } = useProduct();
  const { workspace } = useSession();
  const audit = useAudit();
  return (
    <>
      <div className={`workspace-hero ${workspace?.role === 'ADMIN' ? 'admin' : 'participant'}`}>
        <div className="workspace-hero-heading">
          <div>
            <h1>{workspace?.name}</h1>
            <p>{t('Shared GPU pool · persistent queue')}</p>
          </div>
          <span className="role-pill">{t(workspace?.role === 'ADMIN' ? 'Administrator' : 'Participant')}</span>
        </div>
        <div className="workspace-hero-footer">
          <Link className="btn accent" to="/workers">
            {t('GPU machines')}
          </Link>
          <Link className="btn" to="/experiments">
            {t('Experiments')}
          </Link>
        </div>
      </div>
      <LabMembership />
      <section className="card">
        <div className="ch">
          <h2>{t('Activity')}</h2>
        </div>
        <div className="cb">
          {audit.isError && <p role="alert">{t('Activity unavailable')}</p>}
          {audit.data?.slice(0, 20).map((entry) => (
            <p key={entry.auditId} className="activity-entry">
              <time>{new Date(entry.createdAt).toLocaleTimeString()}</time>
              <span>
                {t(entry.action)}
                <span className="hint"> · {entry.actorUserId}</span>
              </span>
            </p>
          ))}
        </div>
      </section>
    </>
  );
}
