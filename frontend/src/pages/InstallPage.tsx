import { CopyValue, useProduct } from '@heteroes/product-ui';
import { PublicHeader } from '../components/common/PublicHeader';
import { useState } from 'react';
import { Link, useSearchParams } from 'react-router';
import { useSession } from '../app/session';

import { LinuxLabCommand, LinuxWorkerCommand } from '../components/common/LinuxWorkerCommand';
import { useInstallerManifest } from '../hooks/useInstallerManifest';
import { coordinatorInstallCommand } from '../lib/linuxInstall';

const GUIDES = 'https://github.com/Anakonkai01/hetero-es/blob/main/docs/guides/';

/** Every installer of this lab on one public page: workers, the coordinator, the Windows app and a lab of your own. */
export function InstallPage() {
  const { t } = useProduct();
  const { session, workspace } = useSession();
  const [params, setParams] = useSearchParams();
  const sections = [
    ['notebook', t('Notebook')],
    ['worker', t('Worker')],
    ['coordinator', t('Coordinator')],
    ['lab', t('Lab Server')],
  ];
  const section = sections.find(([id]) => id === params.get('section'))?.[0] ?? 'worker';
  const sdk = '/notebooks/heteroes-0.0.1-py3-none-any.whl';
  const guide = GUIDES + 'notebook-vi.md';
  const install =
    'python -m pip install "' + window.location.origin + sdk + '" huggingface_hub datasets matplotlib jupyterlab';

  const manifest = useInstallerManifest();
  const [host, setHost] = useState('');
  const windows = manifest.data?.installers.find((item) => item.platform === 'windows');
  const installer = manifest.data?.linuxWorker?.installer.url;
  const coordinator = installer ? coordinatorInstallCommand(installer, window.location.origin, host) : null;
  return (
    <div className="public-site">
      <PublicHeader downloads />
      <main id="main-content" className="install-page">
        <h1>{t('Downloads')}</h1>
        <nav className="section-switch" aria-label={t('Downloads')}>
          {sections.map(([key, title]) => (
            <button key={key} type="button" aria-pressed={section === key} onClick={() => setParams({ section: key })}>
              {title}
            </button>
          ))}
        </nav>
        {section === 'notebook' ? (
          <article className="install-card" data-install="notebook">
            <h2>{t('Run with notebook')}</h2>
            <p>{t('Use Python 3.12 on your own computer. You do not need a GPU.')}</p>
            {(!workspace || !session) && (
              <p className="note">
                <Link to={session ? '/workspace?start=research' : '/login?start=research'}>
                  {t('Sign in and choose a workspace')}
                </Link>
              </p>
            )}
            <h3>{t('1. Install the SDK in a Python environment')}</h3>
            <CopyValue value={install} label="Copy command" />
            <a className="link" href={sdk} download>
              {t('Download SDK wheel')}
            </a>
            <h3>{t('2. Open the example notebook')}</h3>
            <div className="acts">
              <a className="btn pri" href="/notebooks/researcher.ipynb" download>
                {t('Download the example notebook')}
              </a>
              <a className="link" href={guide}>
                {t('Notebook guide (Vietnamese)')}
              </a>
            </div>
            <CopyValue value="python -m jupyter lab researcher.ipynb" label="Copy command" />
            <h3>{t('3. Connect to this lab')}</h3>
            <CopyValue value={window.location.origin} label="Copy address" />
            {workspace && (
              <p>
                {t('Workspace')} · <strong>{workspace.name}</strong>
              </p>
            )}
            <p>{t('The example starts with 8 candidates and 3 generations. Monitor it here or in the notebook.')}</p>
            {workspace && (
              <Link className="btn" to="/experiments">
                {t('Experiments')} →
              </Link>
            )}
          </article>
        ) : manifest.isPending ? (
          <p role="status">{t('Loading…')}</p>
        ) : manifest.isError ? (
          <p className="hint">
            {t('App downloads are unavailable on this server. Ask your administrator for the current installer.')}
          </p>
        ) : (
          <div className="install-content">
            {section === 'coordinator' && (
              <>
                {' '}
                <article className="install-card" data-install="coordinator">
                  <h2>{t('Coordinator')}</h2>
                  <p>
                    {t(
                      'One Linux or WSL2 machine with 11 GB of GPU memory or more. Enter the LAN or Tailscale address the lab sends coordinator traffic to: run the following command on the lab server to find it.',
                    )}
                  </p>
                  <CopyValue value="heteroes-lab connect" label="Copy command" />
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
                <div className="next-pair">
                  <Link className="btn pri" to="/login?start=gpu">
                    {t('Pair a GPU')} →
                  </Link>
                  <span>{t('One code pairs one device and expires after 10 minutes.')}</span>
                </div>
              </>
            )}
            {section === 'worker' && (
              <>
                {' '}
                <article className="install-card" data-install="worker">
                  <h2>{t('Worker')}</h2>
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
                <div className="next-pair">
                  <Link className="btn pri" to="/login?start=gpu">
                    {t('Pair a GPU')} →
                  </Link>
                  <span>{t('One code pairs one device and expires after 10 minutes.')}</span>
                </div>
              </>
            )}
            {section === 'lab' && (
              <>
                {' '}
                <article className="install-card" data-install="lab">
                  <h2>{t('Host a lab')}</h2>
                  <p>
                    {t('For another group: the web page, accounts, queue and storage on a computer without a GPU.')}
                  </p>
                  <LinuxLabCommand manifest={manifest.data} />
                </article>
              </>
            )}
            <aside className="install-guides">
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
            </aside>
          </div>
        )}
      </main>
    </div>
  );
}
