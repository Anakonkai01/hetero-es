import { CopyValue, PreferencesControl, ProductMark, useProduct } from '@heteroes/product-ui';
import { useState } from 'react';
import { Link } from 'react-router';
import { useSession } from '../app/session';
import { AccountMenu } from '../components/common/AccountMenu';
import { LinuxLabCommand, LinuxWorkerCommand } from '../components/common/LinuxWorkerCommand';
import { useInstallerManifest } from '../hooks/useInstallerManifest';
import { coordinatorInstallCommand } from '../lib/linuxInstall';

const GUIDES = 'https://github.com/Anakonkai01/hetero-es/blob/main/docs/guides/';

/** Every installer of this lab on one public page: workers, the coordinator, the Windows app and a lab of your own. */
export function InstallPage() {
  const { t } = useProduct();
  const { session } = useSession();
  const manifest = useInstallerManifest();
  const [host, setHost] = useState('');
  const windows = manifest.data?.installers.find((item) => item.platform === 'windows');
  const installer = manifest.data?.linuxWorker?.installer.url;
  const coordinator = installer ? coordinatorInstallCommand(installer, window.location.origin, host) : null;
  return (
    <div className="public-site">
      <header className="public-header">
        <Link className="public-brand" to="/">
          <ProductMark />
          Hetero<span>ES</span>
        </Link>
        <nav aria-label={t('Primary navigation')}>
          <Link to="/explain">{t('How it works')}</Link>
          <Link to="/install" aria-current="page">
            {t('Downloads')}
          </Link>
        </nav>
        <div className="acts">
          <PreferencesControl />
          <AccountMenu />
          <Link className="btn pri" to={session ? '/dashboard' : '/login'}>
            {t(session ? 'Open dashboard' : 'Sign in')} <span aria-hidden="true">↗</span>
          </Link>
        </div>
      </header>
      <main id="main-content" className="install-page">
        <div className="section-title">
          <div>
            <span className="eyebrow">{t('Downloads')}</span>
            <h1>{t('Bring your computers into this lab.')}</h1>
            <p>
              {t(
                'A lab has exactly one coordinator (the GPU machine that runs the experiments) and any number of workers (GPU machines that score candidates for it). Set up the coordinator first.',
              )}
            </p>
          </div>
        </div>
        {manifest.isPending ? (
          <p role="status">{t('Loading…')}</p>
        ) : manifest.isError ? (
          <p className="hint">
            {t('App downloads are unavailable on this server. Ask your administrator for the current installer.')}
          </p>
        ) : (
          <div className="install-sections">
            <article className="install-card" data-install="coordinator">
              <h2>{t('1. The coordinator')}</h2>
              <p>
                {t(
                  'One Linux or WSL2 machine with 11 GB of GPU memory or more. Enter the LAN or Tailscale address the lab sends coordinator traffic to: on the lab computer, `heteroes-lab connect` prints this command with the right address.',
                )}
              </p>
              <label className="fg">
                {t('Coordinator address (IPv4)')}
                <input
                  value={host}
                  onChange={(event) => setHost(event.target.value)}
                  placeholder="100.101.102.103"
                  inputMode="decimal"
                  spellCheck={false}
                />
              </label>
              {coordinator ? (
                <CopyValue value={coordinator} label="Copy command" />
              ) : (
                <p className="hint">{t('Type an IPv4 address such as 192.168.1.20 to see the command.')}</p>
              )}
            </article>
            <article className="install-card" data-install="worker">
              <h2>{t('2. Workers')}</h2>
              <p>{t('Every other GPU machine. Linux or WSL2 runs every decoder, vLLM included.')}</p>
              <LinuxWorkerCommand manifest={manifest.data} />
              <div className="linux-worker">
                <b>{t('Windows app')}</b>
                <p className="hint">
                  {t(
                    'Strict and Hugging Face runs only (no vLLM). Not code-signed yet: choose More info, then Run anyway. Enter this lab’s address in the app.',
                  )}
                </p>
                {windows ? (
                  <a className="btn" href={windows.url} download={windows.name}>
                    {t('Download for Windows')} ↓
                  </a>
                ) : (
                  <p className="hint">{t('No installer available')}</p>
                )}
                {windows?.sha256 ? <p className="hint mono">{`SHA-256 ${windows.sha256}`}</p> : null}
              </div>
            </article>
            <article className="install-card" data-install="lab">
              <h2>{t('3. A lab of your own')}</h2>
              <p>{t('For another group: the web page, accounts, queue and storage on a computer without a GPU.')}</p>
              <LinuxLabCommand manifest={manifest.data} />
            </article>
            <article className="install-card">
              <h2>{t('Guides')}</h2>
              <ul>
                <li>
                  <a href={GUIDES + 'how-it-works-vi.md'}>{t('How the system works')}</a>
                </li>
                <li>
                  <a href={GUIDES + 'quickstart-vi.md'}>{t('Lend a GPU (Vietnamese)')}</a>
                </li>
                <li>
                  <a href={GUIDES + 'lab-setup-vi.md'}>{t('Host your own lab (Vietnamese)')}</a>
                </li>
              </ul>
            </article>
          </div>
        )}
      </main>
    </div>
  );
}
