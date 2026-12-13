import { PreferencesControl, ProductMark, useProduct } from '@heteroes/product-ui';
import { Link } from 'react-router';
import { useSession } from '../../app/session';
import { AccountMenu } from './AccountMenu';
import { entryPath } from '../../lib/entry';

export function PublicHeader({ downloads = false }: { downloads?: boolean }) {
  const { session, workspace } = useSession();
  const { t } = useProduct();
  return (
    <header className="public-header">
      <Link className="public-brand" to="/">
        <ProductMark />
        Hetero<span>ES</span>
      </Link>
      {!downloads && (
        <Link className="link" to="/install">
          {t('Downloads')}
        </Link>
      )}
      <div className="acts">
        <PreferencesControl />
        <AccountMenu />
        <Link
          className="btn pri"
          to={session ? entryPath(session.user.accountStatus ?? '', !!workspace, null) : '/login'}
        >
          {t(session ? 'Open lab' : 'Sign in')} <span aria-hidden="true">→</span>
        </Link>
      </div>
    </header>
  );
}
