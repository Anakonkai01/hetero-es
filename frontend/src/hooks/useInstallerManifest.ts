import { useQuery } from '@tanstack/react-query';

export type Installer = { platform: string; name: string; url: string; sha256?: string; sizeBytes?: number };
export type Manifest = {
  installers: Installer[];
  serverInstallers?: Installer[];
  // The headless Linux/WSL Worker; older builds publish only the desktop apps.
  linuxWorker?: { installer: { name: string; url: string }; bundle: { name: string; url: string } };
  // The headless Lab Server for Linux and WSL2 (heteroes-lab); a lab publishes it only when it offers it.
  labServer?: { installer: { name: string; url: string }; bundle: { name: string; url: string } };
  privateTransferRequired?: boolean;
};

export function useInstallerManifest() {
  return useQuery({
    queryKey: ['worker-installers'],
    queryFn: async () => {
      const reply = await fetch('/downloads/manifest.json');
      if (!reply.ok) throw Error('BUILD_UNAVAILABLE');
      return reply.json() as Promise<Manifest>;
    },
    retry: false,
  });
}
