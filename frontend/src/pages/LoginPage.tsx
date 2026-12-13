import { entryPath } from '../lib/entry';
import { PreferencesControl, ProductMark, useProduct } from '@heteroes/product-ui';
import { useState, type FormEvent } from 'react';
import { Link, Navigate, useSearchParams } from 'react-router';
import { getRuntimeConfig } from '../app/runtimeConfig';
import { signInWithIdentity } from '../app/identity';
import { useSession } from '../app/session';
import { LoadingState } from '../components/common/LoadingState';
export function LoginPage() {
  const { t } = useProduct();
  const [params] = useSearchParams();
  const start = params.get('start');
  const intent = start === 'research' || start === 'gpu' ? '?start=' + start : '';
  const { session, pending, signIn } = useSession();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [show, setShow] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');
  async function submit(event: FormEvent) {
    event.preventDefault();
    setSending(true);
    setError('');
    try {
      await signIn({ username, password });
    } catch (e) {
      setError(e instanceof Error ? e.message : t('Could not sign in.'));
    } finally {
      setSending(false);
    }
  }
  async function identitySignIn() {
    setSending(true);
    setError('');
    try {
      await signInWithIdentity(start);
    } catch {
      setError(t('Could not sign in.'));
      setSending(false);
    }
  }
  if (pending)
    return (
      <div className="app auth-screen">
        <LoadingState />
      </div>
    );
  if (session)
    return (
      <Navigate to={entryPath(session.user.accountStatus ?? 'PENDING', session.workspaces.length > 0, start)} replace />
    );
  return (
    <div className="auth-layout">
      <aside className="auth-story">
        <Link className="public-brand" to="/">
          <ProductMark />
          HeteroES
        </Link>
        <div>
          <span className="eyebrow">{t('Research together')}</span>
          <h1>
            {t('Your lab.')}
            <br />
            {t('Your next discovery.')}
          </h1>
          <p>{t('Connect your resources, track every experiment and build on your progress.')}</p>
          <div className="auth-art" aria-hidden="true">
            {[2, 4, 3, 6, 5, 8, 7, 10, 9, 12].map((h, i) => (
              <span key={i} style={{ height: `${h * 12}px` }} />
            ))}
          </div>
          <span className="auth-story-caption">{t('EVOLUTION STRATEGIES · DISTRIBUTED COMPUTE')}</span>
        </div>
        <Link to="/">← {t('Back to home')}</Link>
      </aside>
      <main className="auth-main">
        <div className="auth-tools">
          <PreferencesControl />
        </div>
        <section className="auth-form">
          <span className="eyebrow">HETEROES LAB</span>
          <h1>{t('Welcome back.')}</h1>
          <p className="auth-description">{t('Sign in to your lab to continue your research.')}</p>
          {getRuntimeConfig().authMode === 'oidc' ? (
            <div className="demo-form">
              {error && <p role="alert">{error}</p>}
              <button className="btn pri auth-submit" disabled={sending} onClick={() => void identitySignIn()}>
                {t('Sign in with HeteroES ID')}
              </button>
            </div>
          ) : (
            <form onSubmit={submit} className="demo-form">
              <label className="fg">
                {t('Username')}
                <input
                  className="inp"
                  autoFocus
                  autoComplete="username"
                  placeholder={t('Your username')}
                  required
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                />
              </label>
              <div className="fg">
                <label htmlFor="login-password">{t('Password')}</label>
                <span className="password-field">
                  <input
                    id="login-password"
                    className="inp"
                    type={show ? 'text' : 'password'}
                    autoComplete={'current-password'}
                    placeholder={t('Your password')}
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                  />
                  <button
                    type="button"
                    aria-label={t(show ? 'Hide password' : 'Show password')}
                    onClick={() => setShow(!show)}
                  >
                    {t(show ? 'Hide' : 'Show')}
                  </button>
                </span>
              </div>
              {error && (
                <div className="note err" role="alert">
                  {error}
                </div>
              )}
              <button type="submit" className="btn pri auth-submit" disabled={sending}>
                {t(sending ? 'Signing in…' : 'Sign in')} <span aria-hidden="true">→</span>
              </button>
              {
                <p className="auth-register">
                  {t('New to this lab?')} <Link to={'/register' + intent}>{t('Create an account')}</Link>
                </p>
              }
            </form>
          )}
          <div className="auth-help">
            {t('Your administrator approves access to shared resources.')}
            <br />
            <Link to="/">{t('Learn how the lab works')} ↗</Link>
          </div>
        </section>
        <footer className="auth-bottom">HeteroES · {t('Local lab, connected resources.')}</footer>
      </main>
    </div>
  );
}
