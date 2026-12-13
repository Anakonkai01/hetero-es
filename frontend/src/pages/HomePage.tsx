import { useProduct } from '@heteroes/product-ui';
import { Link } from 'react-router';
import { PublicHeader } from '../components/common/PublicHeader';
import { ChipIcon, DashboardIcon, FlaskIcon } from '../components/ui/Icons';

export function HomePage() {
  const { t } = useProduct();
  const entries = [
    [
      '/login?start=research',
      <FlaskIcon />,
      t('Run an experiment'),
      t('Get the notebook and SDK. Choose a model and track scores as the GPUs work.'),
    ],
    [
      '/login?start=gpu',
      <ChipIcon />,
      t('Contribute a GPU'),
      t('Pair a computer with this lab and choose when to share it.'),
    ],
    [
      '/install?section=lab',
      <DashboardIcon />,
      t('Host a lab'),
      t('Set up a server, a coordinator and the GPU machines for your team.'),
    ],
  ] as const;
  return (
    <div className="public-site">
      <PublicHeader />
      <main className="welcome" id="main-content">
        <div className="welcome-intro">
          <div>
            <p className="eyebrow">{t('Distributed research lab')}</p>
            <h1>{t('Train language models on shared GPUs.')}</h1>
            <p>
              {t(
                'HeteroES splits the work of scoring model variants across different GPUs using Evolution Strategies.',
              )}
            </p>
          </div>
          <svg className="work-mark" viewBox="0 0 320 152" fill="none" aria-hidden="true">
            {[0, 1, 2, 3, 4].map((i) => (
              <g key={i}>
                <path
                  d={`M18 76 C80 76 65 ${20 + i * 28} 126 ${20 + i * 28} H194 C255 ${20 + i * 28} 240 76 302 76`}
                  stroke="currentColor"
                  strokeWidth="1.7"
                />
                {Array.from({ length: [6, 4, 7, 5, 3][i] }, (_, n) => (
                  <rect
                    key={n}
                    x={122 + n * 11}
                    y={14 + i * 28}
                    width="8"
                    height="12"
                    rx="1.8"
                    fill="currentColor"
                    stroke="var(--bg)"
                    strokeWidth="2"
                  />
                ))}
              </g>
            ))}
            {[18, 302].map((x) => (
              <circle key={x} cx={x} cy="76" r="9" fill="var(--sf)" stroke="currentColor" strokeWidth="3" />
            ))}
          </svg>
        </div>
        <div className="entry-list">
          {entries.map(([to, icon, title, description]) => (
            <Link className="entry-choice" key={to} to={to}>
              <span className="entry-icon">{icon}</span>
              <div>
                <h2>{title}</h2>
                <p>{description}</p>
              </div>
              <span aria-hidden="true">→</span>
            </Link>
          ))}
        </div>
      </main>
    </div>
  );
}
