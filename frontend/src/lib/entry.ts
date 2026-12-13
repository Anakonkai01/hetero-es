/** Only named intents cross the authentication boundary, never an arbitrary redirect URL. */
export function entryPath(status: string, hasWorkspace: boolean, start: string | null) {
  const approved = status === 'ACTIVE';
  if (approved && start === 'gpu') return '/workers?view=mine';
  if (!approved || !hasWorkspace)
    return '/workspace' + (start === 'gpu' || start === 'research' ? '?start=' + start : '');
  return start === 'research' ? '/install?section=notebook' : '/experiments';
}
