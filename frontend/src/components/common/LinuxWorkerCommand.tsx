import { Link } from 'react-router';
import { CopyValue, useProduct } from '@heteroes/product-ui';
import type { Manifest } from '../../hooks/useInstallerManifest';
import { linuxInstallCommand } from '../../lib/linuxInstall';

/** The one-line Worker install for Linux and WSL2 (the only way there: no desktop app); nothing when this build has none. */
export function LinuxWorkerCommand({ manifest }: { manifest: Manifest | undefined }) {
  const { t } = useProduct();
  const url = manifest?.linuxWorker?.installer.url;
  const command = url ? linuxInstallCommand(url, window.location.origin) : null;
  if (!command) return null;
  return (
    <div className="linux-worker" data-linux-worker>
      <b>{t('Linux or WSL2 (command line)')}</b>
      <p className="hint">
        {t('Paste this line into a terminal. It needs no administrator password and checks every download.')}
      </p>
      <p className="hint">
        {t(
          'It installs vLLM, the default decoder, which needs gcc (sudo apt install gcc). On Windows, run it inside WSL2 with Ubuntu: the Windows app cannot run vLLM.',
        )}
      </p>
      <CopyValue value={command} label="Copy command" />
      <p className="hint">
        {t('This sets the machine up as a worker. The lab’s coordinator uses its own command:')}{' '}
        <Link to="/install?section=coordinator">{t('Downloads')}</Link>
      </p>
      <details className="install-details">
        <summary>{t('Detailed instructions')}</summary>
        <p className="hint">
          {t(
            'It then checks the GPU, asks for a pairing code from GPU machines → Add GPU and keeps the machine online in the background. Afterwards:',
          )}
        </p>
        <pre className="mono">{`heteroes-worker status\nheteroes-worker on | off\nheteroes-worker doctor`}</pre>
      </details>
    </div>
  );
}

/** The one-line Lab Server install for Linux and WSL2 when this lab publishes it; otherwise the handbook link. */
export function LinuxLabCommand({ manifest }: { manifest: Manifest | undefined }) {
  const { t } = useProduct();
  const url = manifest?.labServer?.installer.url;
  const command = url ? linuxInstallCommand(url, window.location.origin, 'install-lab.sh') : null;
  if (!command)
    return (
      <>
        <p>{t('On Linux the lab runs as a service from the command line (see the handbook).')}</p>
        <a className="btn" href="https://github.com/Anakonkai01/hetero-es/blob/main/docs/guides/lab-setup-vi.md">
          {t('Open setup guide')}
        </a>
      </>
    );
  return (
    <div className="linux-worker" data-linux-lab>
      <b>{t('Linux or WSL2 (command line)')}</b>
      <p className="hint">
        {t(
          'Paste this line into a terminal on the computer that will host the lab. It needs no GPU and no administrator password.',
        )}
      </p>
      <CopyValue value={command} label="Copy command" />
      <details className="install-details">
        <summary>{t('Detailed instructions')}</summary>
        <p className="hint">
          {t(
            'It asks for the address workers use (LAN or Tailscale), the administrator, the storage folder, the coordinator GPU machine and how to reach the lab from outside: your own domain on Cloudflare, a temporary address, or the private network only. Afterwards:',
          )}
        </p>
        <pre className="mono">{`heteroes-lab status\nheteroes-lab config domain example.com\nheteroes-lab config coordinator 100.101.102.103\nheteroes-lab doctor`}</pre>
      </details>
    </div>
  );
}
