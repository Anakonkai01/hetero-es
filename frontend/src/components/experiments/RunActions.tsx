import { useProduct } from '@heteroes/product-ui';
import { useAppState } from '../../app/appState';
import { fileStem, saveText } from '../../lib/chartExport';
import { generationsCsv, summaryMarkdown } from '../../lib/exportRun';
import type { Experiment } from '../../types/experiment';
import type { Generation } from '../../types/generation';

export function RunActions({
  experiment,
  generations,
  chart,
}: {
  experiment: Experiment;
  generations: Generation[];
  chart?: () => SVGSVGElement | null;
}) {
  const { t } = useProduct();
  const { flash } = useAppState();
  const stem = fileStem(experiment.name);
  async function png() {
    const svg = chart?.();
    if (!svg) {
      flash(t('Open Monitor to export the reward chart.'));
      return;
    }
    try {
      const { svgToPngBlob, saveBlob } = await import('../../lib/chartExport');
      saveBlob(await svgToPngBlob(svg), `${stem}-reward.png`);
    } catch {
      flash(t('Could not create the image.'));
    }
  }
  return (
    <div className="run-actions">
      <details className="export-menu">
        <summary className="btn">{t('Export')} ▾</summary>
        <div
          role="menu"
          onClick={(event) => {
            (event.currentTarget.closest('details') as HTMLDetailsElement).open = false;
          }}
        >
          <button
            type="button"
            role="menuitem"
            onClick={() => saveText(generationsCsv(experiment, generations), `${stem}-generations.csv`, 'text/csv')}
          >
            {t('Generations (CSV)')}
          </button>
          <button
            type="button"
            role="menuitem"
            onClick={() => saveText(summaryMarkdown(experiment, generations), `${stem}-summary.md`, 'text/markdown')}
          >
            {t('One-page summary (Markdown)')}
          </button>
          <button type="button" role="menuitem" onClick={() => void png()}>
            {t('Reward chart (PNG)')}
          </button>
        </div>
      </details>
    </div>
  );
}
