import { PreferencesControl, useProduct } from '@heteroes/product-ui';
import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router';
import { apiGet } from '../../api/client';
import { useAppState } from '../../app/appState';
import { useSession } from '../../app/session';
import { formatClock } from '../../lib/format';
import type { User } from '../../types/access';
import { ChipIcon, DashboardIcon, FileIcon, FlaskIcon, ListIcon, LogoMark } from '../ui/Icons';
import { CommandPalette } from './CommandPalette';
import { NotificationBell } from './NotificationBell';
import { AccountMenu } from '../common/AccountMenu';
import { useStatusToasts } from './useStatusToasts';
const navigationItems = [
  { label: 'Experiments', path: '/experiments', icon: <FlaskIcon /> },
  { label: 'GPU machines', path: '/workers', icon: <ChipIcon /> },
  { label: 'Workspace', path: '/workspace', icon: <DashboardIcon />, always: true },
  { label: 'Downloads', path: '/install', icon: <FileIcon />, always: true },
];
function contextName(pathname: string) {
  const [, section, id] = pathname.split('/');
  if (section === 'experiments')
    return id === 'compare' ? 'Compare experiments' : id ? 'Experiment detail' : 'Experiments';
  if (section === 'workers') return id ? 'Worker detail' : 'GPU machines';
  if (section === 'operations') return 'Administration';
  if (section === 'profile') return 'Profile';
  return 'Workspace';
}
export function AppLayout() {
  const { t } = useProduct();
  const [menu, setMenu] = useState(false);
  const health = useQuery({
    queryKey: ['control-health'],
    queryFn: () =>
      apiGet<{
        ok: boolean;
      }>('/api/v1/health'),
    enabled: true,
    refetchInterval: 5000,
    retry: 1,
  });
  const { session, workspace, selectWorkspace } = useSession();
  const administrator = Boolean(session?.user.platformAdmin && session.user.accountStatus === 'ACTIVE');
  const accounts = useQuery({
    queryKey: ['platform-users', session?.user.userId],
    queryFn: () => apiGet<User[]>('/api/v1/platform/users'),
    enabled: administrator,
    refetchInterval: 10000,
  });
  const waiting = accounts.data?.filter((user) => user.accountStatus === 'PENDING').length ?? 0;
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const { refresh, lastUpdated, toast } = useAppState();
  useStatusToasts();
  const stale = health.isError;
  const updatedAt = `${formatClock(health.dataUpdatedAt || lastUpdated)} GMT+7`;
  return (
    <div className="app" data-nav-open={menu}>
      <CommandPalette />
      <a href="#main-content" className="skip-link">
        {t('Skip to content')}
      </a>
      <aside className="side" aria-label={t('Primary navigation')}>
        <div className="brand">
          <div className="logo">
            <Link to="/" aria-label={t('Home')}>
              <LogoMark />
            </Link>
            <b>
              {t('Hetero')}
              <i>{t('ES')}</i>
            </b>
          </div>
          <span>{t('Distributed research lab')}</span>
        </div>

        <div className="demo-form" style={{ padding: '0 10px' }}>
          <label className="fg" htmlFor="active-workspace">
            {t('Workspace')}
            <select
              id="active-workspace"
              className="sel"
              value={workspace?.workspaceId ?? ''}
              onChange={(event) => {
                selectWorkspace(event.target.value);
                if (pathname.startsWith('/workspace/')) navigate(`/workspace/${event.target.value}`);
                else if (pathname.startsWith('/experiments/')) navigate('/experiments');
                else if (pathname.startsWith('/workers/')) navigate('/workers');
              }}
            >
              {!session?.workspaces.length && <option value="">{t('No workspace')}</option>}
              {session?.workspaces.map((item) => (
                <option value={item.workspaceId} key={item.workspaceId}>
                  {item.name}
                </option>
              ))}
            </select>
          </label>
        </div>

        <nav className="navl" aria-label={t('Main sections')}>
          {navigationItems
            .filter(
              (item) =>
                item.always ||
                item.path === '/workspace' ||
                item.path === '/profile' ||
                (session?.user.accountStatus === 'ACTIVE' && (workspace || item.path === '/workers')),
            )
            .map((item) => (
              <NavLink
                key={item.path}
                to={item.path}
                onClick={() => setMenu(false)}
                end={item.path === '/'}
                className={({ isActive }) => (isActive && item.path !== '/' ? 'nav on' : 'nav')}
              >
                {item.icon}
                {t(item.label)}
              </NavLink>
            ))}
          {session?.user.platformAdmin && session.user.accountStatus === 'ACTIVE' && (
            <NavLink
              className={({ isActive }) => (isActive ? 'nav on' : 'nav')}
              to="/operations"
              onClick={() => setMenu(false)}
            >
              <ListIcon />
              {t('Administration')}
              {waiting > 0 && (
                <span
                  className="nav-badge"
                  role="status"
                  aria-label={`${waiting} ${t('accounts waiting for approval')}`}
                >
                  {waiting}
                </span>
              )}
            </NavLink>
          )}
        </nav>
        <div className="side-shortcut">
          <kbd>Ctrl K</kbd> {t('Quick search')}
        </div>
      </aside>

      <div className="main">
        <header className="top">
          <button
            className="btn mobile-toggle"
            aria-label={t('Navigation')}
            aria-expanded={menu}
            onClick={() => setMenu(!menu)}
          >
            ☰
          </button>
          <span className="ctx">
            <span>{workspace?.name ?? 'HeteroES'}</span>
            <span aria-hidden="true"> / </span>
            <b>{t(contextName(pathname))}</b>
          </span>

          <div className="top-gap" />
          {session && <NotificationBell />}
          <PreferencesControl />
          <AccountMenu />
        </header>

        <main className="content" id="main-content" tabIndex={-1}>
          {stale && (
            <div className="note warn" role="status">
              <b>{t('Connection to the data source lost.')}</b> {t('Showing stale data, last updated at')}
              {updatedAt}
              {t('. Worker states may have changed; a lost connection does not mean workers are offline.')}{' '}
              <button type="button" className="link" onClick={refresh}>
                {t('Retry')}
              </button>
            </div>
          )}

          {administrator && waiting > 0 && pathname !== '/operations' && (
            <div className="note warn approval-banner" role="status">
              <b>
                {waiting} {t(waiting === 1 ? 'account is waiting for approval.' : 'accounts are waiting for approval.')}
              </b>{' '}
              <Link to="/operations">{t('Review requests')}</Link>
            </div>
          )}

          {session?.user.accountStatus !== 'ACTIVE' && !['/workspace', '/profile'].includes(pathname) ? (
            <p role="status">
              {t('Your account is')}
              {session?.user.accountStatus}
              {t('. Visit your profile or wait for administrator approval.')}
            </p>
          ) : (
            <Outlet key={`${session?.user.userId}:${workspace?.workspaceId}`} />
          )}
        </main>
      </div>

      {toast && (
        <div className="toast" role="status" aria-live="polite">
          {toast}
        </div>
      )}
    </div>
  );
}
