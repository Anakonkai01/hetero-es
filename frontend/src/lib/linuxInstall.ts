// Only plain http(s) addresses made of characters that need no shell quoting inside single quotes.
const SAFE_URL = /^https?:\/\/[A-Za-z0-9.:[\]_~%+-]+(\/[A-Za-z0-9._~%+-]+)*$/;

/** The one-line headless install (Worker or Lab Server) for the server-provided script, or null when the address is unusable.
 *
 * The script embeds the public lab's downloads address; HETEROES_DOWNLOADS makes it fetch the bundle from the same
 * place the script came from (a self-hosted lab, or the private LAN/Tailscale address when transfers must stay private).
 */
export function linuxInstallCommand(
  installerUrl: string,
  origin: string,
  script: 'install-worker.sh' | 'install-lab.sh' = 'install-worker.sh',
): string | null {
  let url: URL;
  try {
    url = new URL(installerUrl, origin);
  } catch {
    return null;
  }
  const href = url.href;
  if (url.search || url.hash || !SAFE_URL.test(href) || !href.endsWith('/' + script)) return null;
  const downloads = href.slice(0, -('/' + script).length);
  return `curl -fsSL '${href}' | HETEROES_DOWNLOADS='${downloads}' bash`;
}

const IPV4 = /^(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)(\.(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)){3}$/;

/** The Worker install that sets the machine up as the lab's coordinator at `host` (its LAN or Tailscale IPv4). */
export function coordinatorInstallCommand(installerUrl: string, origin: string, host: string): string | null {
  const command = linuxInstallCommand(installerUrl, origin);
  if (!command || !IPV4.test(host.trim())) return null;
  return command.replace(/ bash$/, ` HETEROES_COORDINATOR_HOST=${host.trim()} bash`);
}
