import type { User } from '../types/access';
import { Link } from 'react-router';
import { ResourceTelemetry, Status, useProduct, type ResourceObservation } from '@heteroes/product-ui';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useEffect, useState } from 'react';
import { apiDelete, apiGet, apiPatch, apiPost } from '../api/client';
import { useSession } from '../app/session';
import {
  canRemoveDevice,
  defaultApprovalWorkspace,
  deviceErrorKey,
  hiddenCount,
  visibleDevices,
  workspaceName,
} from '../lib/deviceList';
export interface Device {
  stopReason?: string | null;
  blockedRunId?: string | null;
  deviceId: string;
  workerId: string;
  displayName: string;
  ownerUserId: string;
  approvalStatus: string;
  bootId: string | null;
  lastSeen: number;
  connectionStatus: string;
  contributionEnabled: boolean;
  contributionDesired?: boolean;
  keepContributionAfterReboot?: boolean;
  workspaceId: string | null;
  ownerWorkspaces?: { workspaceId: string; name: string }[];
  computeUrl: string;
  bulkUrl?: string;
  telemetry?: ResourceObservation | null;
  allocatedTo?: string;
  physicalResourceId?: string;
  selfTest: { gpuName: string; vramTotalMb: number; coordinator: boolean; passed: boolean };
}

function EndpointForm({ device, save, pending }: { device: Device; save: (body: unknown) => void; pending: boolean }) {
  const { t } = useProduct();
  const [compute, setCompute] = useState(device.computeUrl);
  const [bulk, setBulk] = useState(device.bulkUrl ?? device.computeUrl);
  return (
    <details className="advanced-panel">
      <summary>{t('Connection addresses')}</summary>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          save({ computeUrl: compute, bulkUrl: bulk });
        }}
      >
        <label className="fg">
          {t('Compute control URL')}
          <input className="inp" type="url" required value={compute} onChange={(e) => setCompute(e.target.value)} />
        </label>
        <label className="fg">
          {t('Private file transfer URL')}
          <input className="inp" type="url" required value={bulk} onChange={(e) => setBulk(e.target.value)} />
        </label>
        <p className="hint">{t('Turn contribution OFF and wait for all jobs to stop before changing addresses.')}</p>
        <button className="btn" disabled={pending || device.contributionEnabled || Boolean(device.allocatedTo)}>
          {t('Save addresses')}
        </button>
      </form>
    </details>
  );
}
/** The device's name, which its owner or an administrator can change in place. */
function DeviceTitle({ device, editable, save }: { device: Device; editable: boolean; save: (name: string) => void }) {
  const { t } = useProduct();
  const [draft, setDraft] = useState<string | null>(null);
  if (draft === null)
    return (
      <div className="device-heading">
        <h3>{device.displayName}</h3>
        {editable && (
          <button className="btn" onClick={() => setDraft(device.displayName)}>
            {t('Rename')}
          </button>
        )}
      </div>
    );
  return (
    <form
      className="device-heading"
      onSubmit={(event) => {
        event.preventDefault();
        if (draft.trim()) save(draft.trim());
        setDraft(null);
      }}
    >
      <input
        className="inp"
        aria-label={t('Device name')}
        maxLength={100}
        autoFocus
        value={draft}
        onChange={(e) => setDraft(e.target.value)}
      />
      <button className="btn pri" disabled={!draft.trim()}>
        {t('Save')}
      </button>
      <button type="button" className="btn" onClick={() => setDraft(null)}>
        {t('Cancel')}
      </button>
    </form>
  );
}
export function LabDevices({ administration = false }: { administration?: boolean }) {
  const { t, preferences } = useProduct();
  const { session, workspace } = useSession();
  const accounts = useQuery({
    queryKey: ['platform-users', session?.user.userId],
    queryFn: () => apiGet<User[]>('/api/v1/platform/users'),
    enabled: administration && !!session?.user.platformAdmin,
  });
  const owners = new Map(accounts.data?.map((user) => [user.userId, user.username]));
  const ownerMissing = (d: Device) => !d.ownerWorkspaces?.some((w) => w.workspaceId === workspace?.workspaceId);
  const selectedWorkspace = (d: Device) => {
    const requested = approvalTarget[d.deviceId];
    return d.ownerWorkspaces?.some((w) => w.workspaceId === requested) ? requested : defaultApprovalWorkspace(d);
  };
  const cache = useQueryClient();
  const devices = useQuery({
    queryKey: ['devices', session?.user.userId, administration],
    queryFn: () => apiGet<Device[]>(administration ? '/api/v1/platform/devices' : '/api/v1/devices'),
    enabled: Boolean(session),
    refetchInterval: 3000,
  });
  const [code, setCode] = useState('');
  const [expires, setExpires] = useState(0);
  const [now, setNow] = useState(() => Date.now());
  const [copied, setCopied] = useState(false);
  const [pairError, setPairError] = useState('');
  const [approvalTarget, setApprovalTarget] = useState<Record<string, string>>({});
  const [showRevoked, setShowRevoked] = useState(false);
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, []);
  const pairing = useMutation({
    mutationFn: () => apiPost<{ code: string; expiresInSeconds: number }>('/api/v1/devices/pairing-codes', {}),
    onSuccess: (r) => {
      setCode(r.code);
      setExpires(Date.now() + r.expiresInSeconds * 1000);
      setCopied(false);
      setPairError('');
    },
  });
  const action = useMutation({
    mutationFn: (a: { path: string; body?: unknown; patch?: boolean; remove?: boolean }) =>
      a.remove ? apiDelete(a.path) : a.patch ? apiPatch(a.path, a.body) : apiPost(a.path, a.body),
    onSuccess: () => cache.invalidateQueries(),
  });
  const seconds = Math.max(0, Math.ceil((expires - now) / 1000));
  return (
    <section className="card">
      <div className="ch">
        <h2>{t(administration ? 'Device approval' : 'My devices')}</h2>
      </div>
      <div className="cb">
        {(action.error || devices.error || pairing.error) && (
          <p className="note err" role="alert">
            {(() => {
              const message = (action.error ?? devices.error ?? pairing.error)?.message;
              const known = deviceErrorKey(message);
              return known ? t(known) : message;
            })()}
          </p>
        )}
        {!administration && (
          <div className="pairing-panel">
            <div>
              <h3>{t('Pair a GPU')}</h3>
              <ol className="pair-steps">
                <li>
                  <Link className="link" to="/install?section=worker">
                    {t('Install the worker')}
                  </Link>{' '}
                  {t('on the computer with the GPU.')}
                </li>
                <li>{t('When the terminal asks, paste a new code. The Windows app pairs automatically.')}</li>
                <li>
                  <Link className="link" to="/workspace">
                    {t('Join a workspace')}
                  </Link>{' '}
                  {t('before approval. You can pair first. The lab administrator approves this GPU here.')}
                </li>
                <li>{t('Once approved, turn contribution ON when you are ready.')}</li>
              </ol>
              {session?.user.platformAdmin && (
                <Link className="link" to="/workers?view=approvals">
                  {t('Device approval')} →
                </Link>
              )}
            </div>
            <div>
              <p className="hint">{t('One code pairs one device and expires after 10 minutes.')}</p>
              <button className="btn pri" disabled={pairing.isPending} onClick={() => pairing.mutate()}>
                {t('Create pairing code')}
              </button>
              {code && (
                <>
                  <p className="pairing-code">{seconds ? code : t('Pairing code expired')}</p>
                  <p>
                    {t('Expires in')} {Math.floor(seconds / 60)}:{String(seconds % 60).padStart(2, '0')}
                  </p>
                  <button
                    className="btn"
                    disabled={!seconds}
                    onClick={() => {
                      void navigator.clipboard
                        .writeText(code)
                        .then(() => setCopied(true))
                        .catch(() => setPairError(t('Select and copy the code manually.')));
                    }}
                  >
                    {t(copied ? 'Copied' : 'Copy code')}
                  </button>
                  {pairError && <p role="alert">{pairError}</p>}
                </>
              )}
            </div>
          </div>
        )}
        {devices.isPending && <p role="status">{t('Loading…')}</p>}
        {devices.data?.length === 0 && <p className="note">{t('No devices paired yet.')}</p>}
        {administration && devices.data && hiddenCount(devices.data) > 0 && (
          <label className="fg inline">
            <input type="checkbox" checked={showRevoked} onChange={(e) => setShowRevoked(e.target.checked)} />{' '}
            {t('Show revoked devices')} ({hiddenCount(devices.data)})
          </label>
        )}
        <div className="device-cards">
          {(administration ? visibleDevices(devices.data ?? [], showRevoked) : devices.data)?.map((d) => (
            <article className="device-card" key={d.deviceId} data-device={d.workerId}>
              <DeviceTitle
                device={d}
                editable={d.ownerUserId === session?.user.userId || administration}
                save={(name) =>
                  action.mutate({ path: '/api/v1/devices/' + d.deviceId, patch: true, body: { displayName: name } })
                }
              />
              <p>
                {d.selfTest.gpuName} · {(d.selfTest.vramTotalMb / 1024).toFixed(1)} {t('GiB')}
              </p>
              <p className="device-identity">
                {d.workerId} · {t(d.selfTest.coordinator ? 'Coordinator capable' : 'Worker')}
              </p>
              {administration && owners.has(d.ownerUserId) && (
                <p>
                  {t('Device owner')} · <b>@{owners.get(d.ownerUserId)}</b>
                </p>
              )}
              <div className="device-statuses">
                <Status value={d.approvalStatus} />
                <Status value={d.connectionStatus} />
                {d.contributionDesired && !d.contributionEnabled && (
                  <span className="hint" role="status">
                    {t('Waiting for the worker to confirm contribution.')}
                  </span>
                )}
                <Status value={d.contributionEnabled ? 'ON' : 'OFF'} />
                <Status value={d.allocatedTo ? 'Allocated' : 'Idle'} />
              </div>
              {d.approvalStatus === 'PENDING' && (
                <p className="note">
                  {t(
                    administration
                      ? 'Confirm the owner’s workspace before approval.'
                      : 'Paired. Waiting for the lab administrator to approve this GPU.',
                  )}
                </p>
              )}
              {!administration && d.approvalStatus === 'PENDING' && !session?.workspaces.length && (
                <Link to="/workspace" className="link">
                  {t('Join a workspace')} →
                </Link>
              )}
              <p className="hint">
                {t('Last seen:')}{' '}
                {d.lastSeen
                  ? new Date(d.lastSeen * 1000).toLocaleString(preferences.language === 'vi' ? 'vi-VN' : 'en-US')
                  : t('Never')}{' '}
                ·{' '}
                {session?.workspaces.find((w) => w.workspaceId === d.workspaceId)?.name ??
                  workspaceName(d) ??
                  t('Unassigned')}
              </p>
              <div className="acts">
                {administration && d.approvalStatus === 'PENDING' && (
                  <>
                    {/* the lab approves a device only into a workspace its owner belongs to */}
                    {!!d.ownerWorkspaces?.length && (
                      <label className="fg">
                        {t('Approval workspace')}
                        <select
                          className="sel"
                          value={selectedWorkspace(d)}
                          onChange={(e) => setApprovalTarget({ ...approvalTarget, [d.deviceId]: e.target.value })}
                        >
                          {(d.ownerWorkspaces ?? []).map((w) => (
                            <option value={w.workspaceId} key={w.workspaceId}>
                              {w.name}
                            </option>
                          ))}
                        </select>
                      </label>
                    )}
                    {!d.ownerWorkspaces?.length && (
                      <p className="hint">{t('The owner of this device is not in any workspace yet.')}</p>
                    )}
                    {ownerMissing(d) && workspace?.role === 'ADMIN' && owners.has(d.ownerUserId) && (
                      <Link
                        className="link"
                        to={'/workspace/' + workspace.workspaceId}
                        state={{ invite: owners.get(d.ownerUserId) }}
                      >
                        {t('Invite the owner')} · {workspace.name} →
                      </Link>
                    )}
                    {ownerMissing(d) && workspace?.role !== 'ADMIN' && (
                      <p>
                        {t('Ask a workspace administrator to invite the owner. The owner must accept before approval.')}
                      </p>
                    )}
                    <button
                      className="btn accent"
                      disabled={action.isPending || !d.selfTest.passed || !selectedWorkspace(d)}
                      onClick={() =>
                        action.mutate({
                          path: '/api/v1/platform/devices/' + d.deviceId,
                          patch: true,
                          body: {
                            approved: true,
                            workspaceId: selectedWorkspace(d),
                          },
                        })
                      }
                    >
                      {t('Approve device')}
                    </button>
                  </>
                )}
                {d.ownerUserId === session?.user.userId && d.approvalStatus === 'APPROVED' && (
                  <button
                    className={d.contributionEnabled ? 'btn' : 'btn pri'}
                    disabled={action.isPending || !d.bootId || d.connectionStatus !== 'ONLINE'}
                    onClick={() =>
                      action.mutate({
                        path: '/api/v1/devices/' + d.deviceId + '/contribution',
                        body: { enabled: !(d.contributionDesired ?? d.contributionEnabled), bootId: d.bootId },
                      })
                    }
                  >
                    {t((d.contributionDesired ?? d.contributionEnabled) ? 'Turn OFF' : 'Turn ON')}
                  </button>
                )}
                {d.ownerUserId === session?.user.userId && d.approvalStatus === 'APPROVED' && (
                  <label className="check">
                    <input
                      type="checkbox"
                      checked={Boolean(d.keepContributionAfterReboot)}
                      disabled={action.isPending}
                      onChange={(event) =>
                        action.mutate({
                          path: '/api/v1/devices/' + d.deviceId + '/contribution',
                          patch: true,
                          body: { keepAfterReboot: event.target.checked },
                        })
                      }
                    />
                    {t('Keep ON after restart')}
                  </label>
                )}
                {administration && d.approvalStatus === 'APPROVED' && (
                  <button
                    className="btn subtle-danger"
                    disabled={action.isPending}
                    onClick={() => {
                      if (window.confirm(t('Revoke this device and request safe cancellation?')))
                        action.mutate({
                          path: '/api/v1/platform/devices/' + d.deviceId,
                          patch: true,
                          body: { approved: false },
                        });
                    }}
                  >
                    {t('Revoke device')}
                  </button>
                )}
                {(administration || d.ownerUserId === session?.user.userId) && canRemoveDevice(d) && (
                  <button
                    className="btn subtle-danger"
                    disabled={action.isPending || Boolean(d.allocatedTo)}
                    onClick={() => {
                      if (
                        window.confirm(
                          t(
                            'Delete this device? It is revoked and removed at once: the computer has to be paired again to come back. Its history stays in the audit log.',
                          ),
                        )
                      )
                        action.mutate({ path: '/api/v1/devices/' + d.deviceId, remove: true });
                    }}
                  >
                    {t(d.approvalStatus === 'PENDING' ? 'Decline and delete' : 'Delete')}
                  </button>
                )}
              </div>
              {d.ownerUserId === session?.user.userId && d.selfTest.coordinator && (
                <EndpointForm
                  device={d}
                  pending={action.isPending}
                  save={(body) =>
                    action.mutate({ path: '/api/v1/devices/' + d.deviceId + '/endpoints', patch: true, body })
                  }
                />
              )}
              {!administration && (
                <details className="advanced-panel">
                  <summary>{t('Resource monitoring')}</summary>
                  <div>
                    <ResourceTelemetry observation={d.telemetry} online={d.connectionStatus === 'ONLINE'} />
                  </div>
                </details>
              )}
            </article>
          ))}
        </div>
        <p className="hint">
          {t(
            'Contribution starts OFF after each agent restart unless Keep ON after restart is ticked. A member offline for 10 minutes after its run finished no longer holds the other devices.',
          )}
        </p>
      </div>
    </section>
  );
}
