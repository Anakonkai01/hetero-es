import { fleetResources, useObservationTime, useProduct } from '@heteroes/product-ui';
import { useState } from 'react';
import { Stat } from '../components/ui/Stat';
import { useWorkers } from '../hooks/useWorkers';
export function FleetEnergy() {
  const [energyPeriod, setEnergyPeriod] = useState<'todayWh' | 'monthWh' | 'lifetimeWh'>('todayWh');
  const now = useObservationTime();
  const { t } = useProduct();
  const devices = useWorkers().data ?? [];
  const unique = new Map(
    devices.filter((w) => w.status === 'ONLINE').map((w) => [w.physicalResourceId ?? w.workerId, w]),
  );
  const power = [...unique.values()].filter(
    (w) => w.telemetry?.gpu?.powerDrawW != null && now - (w.telemetry.receivedAt ?? w.telemetry.sampledAt) < 30,
  );
  const watts = power.reduce((sum, w) => sum + (w.telemetry?.gpu?.powerDrawW ?? 0), 0);
  const fleet = fleetResources(
    devices.flatMap((w) => (w.telemetry ? [w.telemetry] : [])),
    now,
  );
  const energy = fleet.energyComponents.length
    ? fleet.energyComponents.reduce((sum, c) => sum + c.energy[energyPeriod], 0)
    : null;
  return (
    <details className="card fleet-energy advanced-panel" style={{ padding: '4px 20px' }}>
      <summary>{t('Fleet power & energy')}</summary>
      <div className="cb" style={{ padding: '0 0 16px' }}>
        <div className="stats">
          <Stat
            label={t('Observed GPU power')}
            value={power.length ? watts.toFixed(0) : '—'}
            unit="W"
            note={t('GPUs reporting fresh power samples')}
          />
          <Stat
            label={t('CPU package power')}
            value={fleet.cpuW?.toFixed(1) ?? '—'}
            unit="W"
            note={t('Fresh package sensors')}
          />
          <Stat
            label={t('Measured component subtotal')}
            value={fleet.componentW?.toFixed(1) ?? '—'}
            unit="W"
            note={t('Available components only')}
          />
          <Stat
            label={t('Whole machine (AC)')}
            value={fleet.wholeW?.toFixed(1) ?? '—'}
            unit="W"
            note={`${fleet.wholeCount} / ${fleet.hostCount} ${t('hosts with fresh wall meters')}`}
          />
          <Stat
            label={t('Cumulative energy')}
            value={energy == null ? '—' : (energy / 1000).toFixed(4)}
            unit="kWh"
            note={t('Recorded observations')}
          />
        </div>
        <label className="fleet-period">
          {t('Energy period')}
          <select value={energyPeriod} onChange={(e) => setEnergyPeriod(e.target.value as typeof energyPeriod)}>
            <option value="todayWh">{t('Today')}</option>
            <option value="monthWh">{t('This month')}</option>
            <option value="lifetimeWh">{t('Lifetime')}</option>
          </select>
        </label>
        <p className="info-caption">
          {t(
            'Available component measurements in this workspace. CPU packages and GPUs are deduplicated by hardware identity. Missing sensors and offline time are excluded; energy is not per-job billing.',
          )}
        </p>
      </div>
    </details>
  );
}
