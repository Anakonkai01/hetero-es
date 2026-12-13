import { Status, useProduct } from '@heteroes/product-ui';
import type { useLabOperations } from './useLabOperations';
import { workerLabel } from '../lib/workerIdentity';
type PanelState = ReturnType<typeof useLabOperations>;

export function LabAccountApprovals({ state }: { state: PanelState }) {
  const { t } = useProduct();
  const { users, notice, pending, others, action, session, update } = state;
  return (
    <section className="card approvals">
      <div className="ch">
        <h2>{t('Account approval')}</h2>
        {pending.length > 0 && (
          <span className="count-badge" aria-label={`${pending.length} ${t('accounts waiting for approval')}`}>
            {pending.length}
          </span>
        )}
      </div>
      <div className="cb demo-form">
        {users.error && <p role="alert">{users.error.message}</p>}
        {users.isPending && <p>{t('Loading accounts…')}</p>}
        {notice && (
          <p className="note ok" role="status">
            {notice}
          </p>
        )}
        {users.data && !pending.length && <p className="hint">{t('No accounts are waiting for approval.')}</p>}
        {pending.map((user) => (
          <article className="approval-card" key={user.userId} data-account={user.username}>
            <div>
              <b>{user.displayName}</b>
              <small>
                @{user.username} · {t('Requested an account')}
              </small>
            </div>
            <div className="acts">
              <button
                className="btn accent"
                disabled={action.isPending}
                onClick={() => update(user, { accountStatus: 'ACTIVE' }, `${user.displayName} ${t('was approved.')}`)}
              >
                {t('Approve')}
              </button>
              <button
                className="btn"
                disabled={action.isPending}
                onClick={() => update(user, { accountStatus: 'REJECTED' }, `${user.displayName} ${t('was declined.')}`)}
              >
                {t('Reject')}
              </button>
            </div>
          </article>
        ))}
        <details className="advanced-panel">
          <summary>
            {t('All accounts')} ({others.length})
          </summary>
          {others.map((user) => (
            <div className="request-card" key={user.userId} data-account={user.username}>
              <div>
                <b>
                  {user.displayName} · {user.username}
                </b>
                <small>
                  {t(user.accountStatus ?? 'Unknown')} · {t(user.platformAdmin ? 'Platform administrator' : 'Member')}{' '}
                  {t('· Workspace creation')} {t(user.canCreateWorkspace ? 'allowed' : 'restricted')}
                </small>
              </div>
              <div className="acts">
                {user.accountStatus !== 'ACTIVE' && (
                  <button
                    className="btn accent"
                    disabled={action.isPending}
                    onClick={() =>
                      update(user, { accountStatus: 'ACTIVE' }, `${user.displayName} ${t('was approved.')}`)
                    }
                  >
                    {t('Approve')}
                  </button>
                )}
                {user.accountStatus === 'ACTIVE' && user.userId !== session?.user.userId && (
                  <button
                    className="btn dng"
                    disabled={action.isPending}
                    onClick={() => {
                      if (
                        window.confirm(
                          `${user.username}: ${t('Suspend this account? Queued jobs will be cancelled and active jobs will drain.')}`,
                        )
                      )
                        update(user, { accountStatus: 'SUSPENDED' });
                    }}
                  >
                    {t('Suspend')}
                  </button>
                )}
                {user.userId !== session?.user.userId ? (
                  <details className="more-actions">
                    <summary className="btn">{t('Actions')} ⋯</summary>
                    <div className="acts">
                      <button
                        className="btn"
                        disabled={action.isPending}
                        onClick={() => update(user, { canCreateWorkspace: !user.canCreateWorkspace })}
                      >
                        {t(user.canCreateWorkspace ? 'Revoke workspace creation' : 'Allow workspace creation')}
                      </button>
                      <button
                        className="btn"
                        disabled={action.isPending}
                        onClick={() => action.mutate({ path: `/api/v1/platform/users/${user.userId}/revoke-sessions` })}
                      >
                        {t('Revoke sessions')}
                      </button>
                      <button
                        className="btn"
                        disabled={action.isPending}
                        onClick={() => {
                          if (
                            window.confirm(
                              `${user.username}: ${t('Change the platform administrator permission of this account?')}`,
                            )
                          )
                            update(user, { platformAdmin: !user.platformAdmin });
                        }}
                      >
                        {t(user.platformAdmin ? 'Remove platform admin' : 'Grant platform admin')}
                      </button>
                    </div>
                  </details>
                ) : (
                  <span className="hint">{t('Your account')}</span>
                )}
              </div>
            </div>
          ))}
        </details>
      </div>
    </section>
  );
}

export function LabServiceReservations({ state }: { state: PanelState }) {
  const { t } = useProduct();
  const { ops } = state;
  return (
    <section className="card">
      <div className="ch">
        <h2>{t('Services and reservations')}</h2>
      </div>
      <div className="cb demo-form">
        {ops.error && <p role="alert">{ops.error.message}</p>}
        {ops.data && (
          <>
            <div className="ops-tiles">
              <div>
                <span className="hint">{t('Web and API')}</span>
                <Status value={ops.data.productService} />
              </div>
              <div>
                <span className="hint">{t('GPU scheduling')}</span>
                <Status value={ops.data.runtimeService} />
              </div>
              <div>
                <span className="hint">{t('Queue')}</span>
                <b>{ops.data.queueCount}</b>
              </div>
              <div>
                <span className="hint">{t('Queue status')}</span>
                <Status value={ops.data.dispatchHeld ? 'On hold' : 'Open'} />
              </div>
            </div>
            {ops.data.runtimeIssue && <p className="note warn">{ops.data.runtimeIssue}</p>}
            <p>
              <span className="hint">{t('Quarantine')}: </span>
              {ops.data.quarantinedWorkerIds?.join(', ') || t('None')}
            </p>
            {ops.data.workers.map((w) => (
              <p key={w.workerId}>
                <b title={w.workerId}>{workerLabel(w, w.workerId)}</b> · {t(w.status)} · {w.admissionReason}
                {w.stopReason && (
                  <span className="note warn">
                    {t('Cannot synchronize weights on this connection. Automatic retry is paused temporarily.')}
                  </span>
                )}
              </p>
            ))}
            {ops.data.reservations.length === 0 && <p className="hint">{t('No active reservations.')}</p>}
            {ops.data.reservations.map((r) => (
              <div key={r.runId}>
                <b>
                  {r.runId} · {r.status}
                </b>
                {r.failureReason && <p>{t(r.failureReason)}</p>}
                {Object.entries(r.workerStates).map(([id, state]) => (
                  <p key={id}>
                    {id}: {t(state.confirmed ? 'confirmed' : 'shutdown unknown')} ·{' '}
                    {t(
                      state.alive === true
                        ? 'Alive'
                        : state.alive === false && state.confirmed
                          ? 'Confirmed stopped'
                          : 'Unknown',
                    )}
                  </p>
                ))}
              </div>
            ))}
            {ops.data.recentFailures?.map((r) => (
              <p key={r.runId}>
                {r.runId} · {r.status} · {r.failureReason && t(r.failureReason)}
              </p>
            ))}
          </>
        )}
      </div>
    </section>
  );
}

export function LabRecoveryPanel({ state }: { state: PanelState }) {
  const { t } = useProduct();
  const { ops } = state;
  return (
    <section className="card">
      <div className="ch">
        <h2>{t('Backup and restore')}</h2>
      </div>
      <div className="cb demo-form">
        {ops.isPending ? (
          <p>{t('Loading…')}</p>
        ) : ops.error ? (
          <p role="alert">{ops.error.message}</p>
        ) : (
          <>
            <p>
              {t(
                (ops.data?.recoveryStorageConfigured ?? ops.data?.cloudStorageConfigured)
                  ? 'Backup storage is connected.'
                  : 'Set up backup storage to protect this lab.',
              )}
            </p>
            <p className="hint">
              {t(
                'Checkpoints save model weights between generations. Hourly backups save accounts, settings and run records. Restore them on a new lab using the operator guide.',
              )}
            </p>
          </>
        )}
        {ops.data?.metadataBackup && (
          <p>
            {t('Last metadata backup:')} {ops.data.metadataBackup.status} ·{' '}
            {new Date(ops.data.metadataBackup.createdAt * 1000).toLocaleString()} {ops.data.metadataBackup.errorType}
          </p>
        )}
      </div>
    </section>
  );
}

export function LabPlatformActivity({ state }: { state: PanelState }) {
  const { t } = useProduct();
  const { audit } = state;
  return (
    <section className="card">
      <div className="ch">
        <h2>{t('Platform activity')}</h2>
      </div>
      <div className="cb">
        {audit.error && <p role="alert">{audit.error.message}</p>}
        {audit.data?.slice(0, 30).map((a) => (
          <p key={a.sequence}>
            {a.action} · {a.actor} · {a.target} · {new Date(a.created).toLocaleString()}
          </p>
        ))}
      </div>
    </section>
  );
}

export function DispatchControl({ state }: { state: PanelState }) {
  const { t } = useProduct();
  const { ops, confirmed, setConfirmed, action } = state;
  if (!ops.data?.dispatchHeld) return null;
  return (
    <section className="card cb demo-form">
      <h2>{t('The queue is on hold. New experiments cannot start.')}</h2>
      {ops.data?.dispatchHeld && (
        <>
          <label className="fg">
            <span>
              <input type="checkbox" checked={confirmed} onChange={(e) => setConfirmed(e.target.checked)} />{' '}
              {t('I have reviewed the worker configuration and confirmed this deployment may dispatch jobs.')}
            </span>
          </label>
          <button
            className="btn"
            disabled={!confirmed || action.isPending}
            onClick={() =>
              action.mutate({
                path: '/api/v1/platform/maintenance/resume',
                body: { workerConfigurationConfirmed: true },
              })
            }
          >
            {t('Open queue')}
          </button>
        </>
      )}
    </section>
  );
}
