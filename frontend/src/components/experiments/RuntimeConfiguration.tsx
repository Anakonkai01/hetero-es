import { StepHeader, useProduct } from '@heteroes/product-ui';
import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { Link } from 'react-router';
import { apiGet } from '../../api/client';
import { useScopeKey } from '../../app/session';
import { useWorkers } from '../../hooks/useWorkers';
import { V3Fields } from './V3Fields';
import { POLICY_HINT, POLICY_LABEL } from '../../lib/labels';
import { DEFAULT_V3, v3ReviewRows } from '../../lib/v3Settings';
import { watchdogSettings } from '../../lib/watchdog';
import { suggestCoordinator } from '../../lib/coordinatorChoice';
import type { V3Settings } from '../../types/experiment';
import type { CreateExperimentRequest, Experiment } from '../../types/experiment';
import type { StudyDataset, StudyModel } from './StudyAssets';
interface Capabilities {
  coordinatorDevices?: {
    deviceId: string;
    workerId: string;
    displayName?: string;
    platform?: string;
    updateSecondsPerSeed?: number | null;
    gpu?: boolean;
  }[];
  defaultCoordinatorDeviceId?: string | null;
  modelId: string;
  modelRevision: string;
  workloads: string[];
  schedulerPolicies: string[];
  syncModes: string[];
  workerIds: string[];
}
export function RuntimeConfiguration({
  initial,
  onSave,
  pending,
}: {
  initial?: Experiment;
  onSave: (value: CreateExperimentRequest) => Promise<unknown>;
  pending: boolean;
}) {
  const { t } = useProduct();
  const continuation = initial?.continueFrom;
  const [step, setStep] = useState(0);
  const scope = useScopeKey();
  const workers = useWorkers();
  const cap = useQuery({
    queryKey: ['capabilities', ...scope],
    queryFn: () => apiGet<Capabilities>('/api/v1/capabilities'),
    enabled: scope.every(Boolean),
  });
  // the lab's default coordinator is pre-selected; the creator can still choose another one
  const defaultCoordinator = cap.data?.defaultCoordinatorDeviceId;
  const [name, setName] = useState(initial?.name ?? '');
  const [task, setTask] = useState(initial?.task ?? 'arith16');
  const [generations, setGenerations] = useState(initial?.maxGenerations ?? 3);
  const [candidates, setCandidates] = useState(initial?.candidatesPerGeneration ?? 8);
  const [alpha, setAlpha] = useState(initial?.alpha ?? 0.001);
  const [sigma, setSigma] = useState(initial?.sigma ?? 0.001);
  const [decoder, setDecoder] = useState(
    initial?.decodeEngine ?? (initial?.recipeVersion === 3 ? 'vllm_greedy_v1' : 'hf_generate'),
  );
  const [selected, setSelected] = useState<string[]>(initial?.workerIds ?? []);
  const [coordinatorChoice, setCoordinator] = useState(initial?.coordinatorDeviceId);
  const [interval, setInterval] = useState(initial?.backupPolicy?.interval ?? 1);
  const [retain, setRetain] = useState(initial?.backupPolicy?.retain ?? 3);
  const [policyChoice, setPolicy] = useState<string>(initial?.schedulerPolicy ?? 'greedy-tail');
  const [allowJoin, setAllowJoin] = useState(initial?.allowJoin ?? false);
  // a policy the lab no longer offers (an old template or draft) falls back to the lab's first, recommended one
  const offered = cap.data?.schedulerPolicies ?? [];
  const policy = offered.length && !offered.includes(policyChoice) ? offered[0] : policyChoice;
  const [error, setError] = useState('');
  const [v3, setV3] = useState<V3Settings>({
    weightSpace: initial?.weightSpace ?? DEFAULT_V3.weightSpace,
    antithetic: initial?.antithetic ?? false,
    scorer: initial?.scorer ?? DEFAULT_V3.scorer,
    coefficientRule: initial?.coefficientRule ?? 'zscore@1',
    systemPrompt: initial?.systemPrompt ?? null,
    promptFormat: initial?.promptFormat ?? null,
    pythonCode: initial?.pythonCode ?? [],
    alphaSchedule: initial?.alphaSchedule ?? DEFAULT_V3.alphaSchedule,
    alphaMinimum: initial?.alphaMinimum ?? DEFAULT_V3.alphaMinimum,
    momentumBeta: initial?.momentumBeta ?? DEFAULT_V3.momentumBeta,
    momentumWindow: initial?.momentumWindow ?? DEFAULT_V3.momentumWindow,
    evalChunk: initial?.evalChunk ?? DEFAULT_V3.evalChunk,
    sampler: initial?.sampler ?? DEFAULT_V3.sampler,
    candidateSeedNamespace: initial?.candidateSeedNamespace ?? null,
  });
  const [validationInterval, setValidationInterval] = useState(initial?.validationInterval ?? 1);
  const [auditPercent, setAuditPercent] = useState(Number(((initial?.auditRate ?? 0.05) * 100).toPrecision(15)));
  // D11: empty keeps the lab defaults (hard cap derived from measured speed, stall 300 s)
  const [hardCap, setHardCap] = useState(initial?.hardCapSeconds?.toString() ?? '');
  const [stall, setStall] = useState(initial?.stallSeconds?.toString() ?? '');
  const watchdog = watchdogSettings(hardCap, stall);
  const [version, setVersion] = useState(initial?.recipeVersion ?? 1);
  // the creator's choice wins; otherwise a GPU coordinator is suggested (lib/coordinatorChoice)
  const coordinator =
    coordinatorChoice ??
    suggestCoordinator(
      cap.data?.coordinatorDevices ?? [],
      defaultCoordinator,
      version === 3 && (decoder === 'strict_b22_v1' || decoder === 'vllm_greedy_v1'),
    );
  const [modelId, setModelId] = useState(initial?.modelArtifactId ?? '');
  const [datasetId, setDatasetId] = useState(initial?.datasetIds?.[0] ?? '');
  const [batchSize, setBatchSize] = useState(initial?.batchSize ?? 32);
  const [batchSeed, setBatchSeed] = useState(initial?.batchSeed ?? 11);
  const [schedule, setSchedule] = useState(initial?.sigmaSchedule ?? 'constant');
  const [minimum, setMinimum] = useState(initial?.sigmaMinimum ?? 0.00025);
  const [maxTokens, setMaxTokens] = useState(initial?.maxNewTokens ?? 512);
  const modelList = useQuery({
    queryKey: ['study-models', ...scope],
    queryFn: () => apiGet<StudyModel[]>('/api/v1/models'),
    enabled: scope.every(Boolean),
  });
  const dataList = useQuery({
    queryKey: ['study-datasets', ...scope],
    queryFn: () => apiGet<StudyDataset[]>('/api/v1/datasets'),
    enabled: scope.every(Boolean),
  });
  const customModel = modelList.data?.find((m) => m.modelArtifactId === modelId);
  const available = workers.data ?? [];
  return (
    <form
      className="cb demo-form"
      onSubmit={(event) => {
        event.preventDefault();
        setError('');
        if (version === 3 && v3.antithetic && candidates % 2) {
          setError(t('Antithetic sampling needs an even number of candidates.'));
          return;
        }
        if (version === 3 && 'error' in watchdog) {
          setError(t(watchdog.error));
          return;
        }
        if (step === 0) {
          if (name.trim().length < 3) {
            setError(t('Enter an experiment name.'));
            return;
          }
          setStep(1);
          return;
        }
        if (!cap.data || !selected.length || !coordinator) {
          setError(t('Select workers and a coordinator.'));
          return;
        }
        if (step === 1) {
          setStep(2);
          return;
        }
        if (version >= 2 && (!customModel?.manifest || !datasetId)) {
          setError(t('Select a pinned model and frozen dataset.'));
          return;
        }
        void onSave({
          name,
          modelName: version >= 2 ? customModel!.reference : cap.data.modelId,
          modelArtifactId: version >= 2 ? modelId : 'qwen-pinned',
          task: version === 3 ? 'text_v3' : version === 2 ? 'text_math_v2' : task,
          ...(version >= 2
            ? {
                recipeVersion: version,
                datasetIds: [datasetId],
                batchSize,
                batchSeed,
                sigmaSchedule: schedule,
                sigmaMinimum: minimum,
                maxNewTokens: maxTokens,
                validationInterval,
                ...(version === 3 && !('error' in watchdog)
                  ? {
                      ...v3,
                      evalChunk: decoder === 'vllm_greedy_v1' ? null : v3.evalChunk,
                      auditRate: auditPercent / 100,
                      ...watchdog,
                    }
                  : {}),
              }
            : {}),
          maxGenerations: generations,
          candidatesPerGeneration: candidates,
          alpha,
          sigma,
          decodeEngine: decoder,
          ...(continuation ? { continueFrom: { runId: continuation.runId, pointId: continuation.pointId } } : {}),
          // the strict and vLLM decoders read the live FP16 weights; other runs keep their documents without the field
          ...(version === 3 && (decoder === 'strict_b22_v1' || decoder === 'vllm_greedy_v1')
            ? { evalDtype: 'float16' }
            : {}),
          coordinatorDeviceId: coordinator,
          backupPolicy: { interval, retain },
          workerIds: selected,
          schedulerPolicy: policy as CreateExperimentRequest['schedulerPolicy'],
          syncMode: 'synchronous',
          allowJoin,
        }).catch((e: Error) => setError(e.message));
      }}
    >
      <StepHeader steps={['Setup', 'Resources', 'Review']} current={step} />
      {cap.isError && (
        <p className="note err" role="alert">
          {t('Runtime capabilities unavailable. Check the control service.')}
        </p>
      )}
      {step === 0 && (
        <section className="setup-section">
          <h2>{t('Set up your experiment')}</h2>
          <p className="hint">{t('Choose a workload and experiment size. Technical settings are optional.')}</p>
          <div className="setup-grid">
            <label className="fg">
              {t('Experiment name')}
              <input
                autoFocus
                className="inp"
                required
                minLength={3}
                maxLength={160}
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
            </label>
            <label className="fg">
              {t('Experiment recipe')}
              <select
                className="sel"
                disabled={Boolean(continuation)}
                value={version}
                onChange={(e) => {
                  const next = Number(e.target.value);
                  setVersion(next);
                  // ADR-015: a new Recipe v3 run defaults to the vLLM decoder; saved runs keep their own
                  setDecoder(next === 3 ? 'vllm_greedy_v1' : 'hf_generate');
                }}
              >
                <option value={1}>{t('Built-in workload · Recipe v1')}</option>
                <option value={2}>{t('Math dataset · Recipe v2')}</option>
                <option value={3}>{t('Custom experiment · Recipe v3')}</option>
              </select>
            </label>
            {version === 1 && (
              <label className="fg">
                {t('Workload')}
                <select
                  className="sel"
                  value={task}
                  onChange={(e) => {
                    setTask(e.target.value);
                    if (e.target.value === 'arith16') setDecoder('hf_generate');
                  }}
                >
                  {cap.data?.workloads.map((value) => (
                    <option key={value}>{value}</option>
                  ))}
                </select>
              </label>
            )}
            <label className="fg">
              {t('Maximum generations')}
              <input
                className="inp"
                type="number"
                required
                min={1}
                max={1000}
                value={generations}
                onChange={(e) => setGenerations(Number(e.target.value))}
              />
            </label>
            <label className="fg">
              {t('Candidates per generation')}
              <input
                className="inp"
                type="number"
                required
                min={2}
                max={256}
                value={candidates}
                onChange={(e) => setCandidates(Number(e.target.value))}
              />
            </label>
          </div>
          {version >= 2 && (
            <div className="setup-grid">
              <label className="fg">
                {t('Pinned model')}
                <select
                  className="sel"
                  required
                  disabled={Boolean(continuation)}
                  value={modelId}
                  onChange={(e) => setModelId(e.target.value)}
                >
                  <option value="">{t('Select model')}</option>
                  {modelList.data
                    ?.filter((m) => m.manifest && ['REGISTERED', 'READY'].includes(m.status))
                    .map((m) => (
                      <option key={m.modelArtifactId} value={m.modelArtifactId}>
                        {m.name} · {m.revision}
                      </option>
                    ))}
                </select>
              </label>
              <label className="fg">
                {t('Frozen dataset')}
                <select className="sel" required value={datasetId} onChange={(e) => setDatasetId(e.target.value)}>
                  <option value="">{t('Select dataset')}</option>
                  {dataList.data
                    ?.filter((d) => (d.recipeVersion ?? 2) === version)
                    .map((d) => (
                      <option key={d.datasetId} value={d.datasetId}>
                        {d.name} · {d.counts.train}/{d.counts.validation}/{d.counts.test}
                      </option>
                    ))}
                </select>
              </label>
              <label className="fg">
                {t('Batch size')}
                <input
                  className="inp"
                  type="number"
                  required
                  min={1}
                  max={1024}
                  value={batchSize}
                  onChange={(e) => setBatchSize(Number(e.target.value))}
                />
              </label>
              <label className="fg">
                {t('Batch seed')}
                <input
                  className="inp"
                  type="number"
                  required
                  min={0}
                  value={batchSeed}
                  onChange={(e) => setBatchSeed(Number(e.target.value))}
                />
              </label>
              <label className="fg">
                {t('Sigma schedule')}
                <select className="sel" value={schedule} onChange={(e) => setSchedule(e.target.value)}>
                  <option value="constant">constant</option>
                  <option value="cosine">cosine</option>
                </select>
              </label>
              <label className="fg">
                {t('Minimum sigma')}
                <input
                  className="inp"
                  type="number"
                  required
                  min={1e-7}
                  max={sigma}
                  step="any"
                  value={minimum}
                  onChange={(e) => setMinimum(Number(e.target.value))}
                />
              </label>
              <label className="fg">
                {t('Maximum output tokens')}
                <input
                  className="inp"
                  type="number"
                  required
                  min={1}
                  max={2048}
                  value={maxTokens}
                  onChange={(e) => setMaxTokens(Number(e.target.value))}
                />
              </label>
              <Link className="link" to="/models">
                {t('Import models and datasets')}
              </Link>
            </div>
          )}
          {version === 3 && (
            <V3Fields
              automaticBatching={decoder === 'vllm_greedy_v1'}
              value={v3}
              onChange={setV3}
              alpha={alpha}
              lockWeightSpace={Boolean(continuation)}
            />
          )}
          {version === 3 && (
            <label className="fg">
              {t('Audit rate (%)')}
              <input
                className="inp"
                type="number"
                required
                min={0}
                max={100}
                step="any"
                value={auditPercent}
                aria-label={t('Audit rate (%)')}
                aria-describedby="audit-rate-help"
                onChange={(e) => setAuditPercent(Number(e.target.value))}
              />
              <small id="audit-rate-help">
                {t('0 disables audits; 100 selects every candidate for another worker to check.')}
              </small>
            </label>
          )}
          {version === 3 && (
            <label className="fg">
              {t('Generation hard cap (seconds)')}
              <input
                className="inp"
                type="number"
                min={60}
                max={604800}
                step="any"
                value={hardCap}
                placeholder={t('Automatic')}
                aria-describedby="hard-cap-help"
                onChange={(e) => setHardCap(e.target.value)}
              />
              <small id="hard-cap-help">
                {t('Empty: derived from measured speed. A restart does not extend a generation past this limit.')}
              </small>
            </label>
          )}
          {version === 3 && (
            <label className="fg">
              {t('Stall time (seconds)')}
              <input
                className="inp"
                type="number"
                min={30}
                max={604800}
                step="any"
                value={stall}
                placeholder="300"
                aria-describedby="stall-help"
                onChange={(e) => setStall(e.target.value)}
              />
              <small id="stall-help">
                {t('The run stops when no stage makes progress for this long. Empty: 300 seconds.')}
              </small>
            </label>
          )}
          {version >= 2 && (
            <label className="fg">
              {t('Validation interval')}
              <input
                className="inp"
                type="number"
                required
                min={1}
                max={1000}
                value={validationInterval}
                onChange={(e) => setValidationInterval(Number(e.target.value))}
              />
            </label>
          )}
          <p className="hint">
            {version >= 2 ? customModel?.reference : cap.data?.modelId} · {t('Pinned runtime model')}
          </p>
          <details className="advanced-panel">
            <summary>{t('Advanced settings')}</summary>
            <div className="setup-grid">
              <label className="fg">
                {t('Alpha')}
                <input
                  className="inp"
                  type="number"
                  required
                  min={0.0000001}
                  max={1}
                  step="any"
                  value={alpha}
                  onChange={(e) => setAlpha(Number(e.target.value))}
                />
              </label>
              <label className="fg">
                {t('Sigma')}
                <input
                  className="inp"
                  type="number"
                  required
                  min={0.0000001}
                  max={1}
                  step="any"
                  value={sigma}
                  onChange={(e) => setSigma(Number(e.target.value))}
                />
              </label>
              <label className="fg">
                {t('Decoder')}
                <select className="sel" value={decoder} onChange={(e) => setDecoder(e.target.value)}>
                  {version === 3 && <option value="vllm_greedy_v1">{t('vLLM (default, fastest)')}</option>}
                  {version === 3 && <option value="strict_b22_v1">{t('Strict FP16, bit-exact on every GPU')}</option>}
                  {(version === 3 || (version === 1 && task !== 'arith16')) && <option>{t('hf_compact')}</option>}
                  <option>{t('hf_generate')}</option>
                </select>
              </label>
              {decoder === 'vllm_greedy_v1' ? (
                <>
                  <p className="hint">
                    {t('FP16 evaluation of the live weights with vLLM · canonical CPU noise · exact worker restore.')}
                  </p>
                  <p className="hint">
                    {t(
                      'Every selected device needs vLLM on Linux or WSL2 (refresh its self-test after installing it). For LoRA, choose a different decoder.',
                    )}
                  </p>
                  <p className="hint">
                    {t(
                      'vLLM batches prompts automatically. Audits require matching GPU models, software versions and engine settings. Choose the strict decoder for audits across GPU models.',
                    )}
                  </p>
                </>
              ) : decoder === 'strict_b22_v1' ? (
                <>
                  <p className="hint">
                    {t('FP16 evaluation of the live weights · canonical CPU noise · exact worker restore.')}
                  </p>
                  <p className="hint">
                    {t('Every selected device needs the model check for the strict decoder (Models page).')}
                  </p>
                  <p className="hint">
                    {t('Sharing a GPU with the coordinator requires a model qualification and enough measured VRAM.')}
                  </p>
                </>
              ) : (
                <p className="hint">{t('FP32 evaluation · canonical CPU noise · exact worker restore.')}</p>
              )}
              <p className="hint">
                {t('Pinned revision:')} {cap.data?.modelRevision}
              </p>
            </div>
          </details>
        </section>
      )}
      {step === 1 && (
        <section className="setup-section">
          <h2>{t('Choose your GPU resources')}</h2>
          <p className="hint">
            {t(
              'Jobs wait in the queue while selected devices are offline or contribution is OFF. Closing the browser does not cancel the job.',
            )}
          </p>
          <label className="fg">
            {t('Coordinator')}
            <select className="sel" required value={coordinator} onChange={(e) => setCoordinator(e.target.value)}>
              <option value="">{t('Select coordinator')}</option>
              {cap.data?.coordinatorDevices?.map((d) => (
                <option key={d.deviceId} value={d.deviceId}>
                  {d.displayName ?? d.workerId}
                </option>
              ))}
            </select>
          </label>
          {(() => {
            // the update of a generation: one noise pass per seed (momentum adds earlier generations' seeds)
            const chosen = cap.data?.coordinatorDevices?.find((d) => d.deviceId === coordinator);
            if (!chosen?.updateSecondsPerSeed) return null;
            const seeds = version === 3 && v3.momentumBeta ? candidates * v3.momentumWindow : candidates;
            return (
              <p className="hint">
                {t('Update on this coordinator: about')} {Math.ceil(chosen.updateSecondsPerSeed * seeds)}{' '}
                {t('s per generation')}
              </p>
            );
          })()}
          <label className="fg">
            {t('Scheduling policy')}
            <select className="sel" value={policy} onChange={(e) => setPolicy(e.target.value)}>
              {offered.map((name) => (
                <option key={name} value={name}>
                  {t(POLICY_LABEL[name] ?? name)}
                </option>
              ))}
            </select>
          </label>
          {POLICY_HINT[policy] && <p className="hint">{t(POLICY_HINT[policy])}</p>}
          <label className="fg">
            {t('Let idle eligible workers of this workspace join while it runs')}
            <input type="checkbox" checked={allowJoin} onChange={(e) => setAllowJoin(e.target.checked)} />
          </label>
          <fieldset className="worker-picker">
            <legend>{t('Configured workers')}</legend>
            {workers.isError && <p role="alert">{t('Worker status unavailable')}</p>}
            {available.map((worker) => (
              <label className={selected.includes(worker.workerId) ? 'selected' : ''} key={worker.workerId}>
                <input
                  type="checkbox"
                  checked={selected.includes(worker.workerId)}
                  onChange={() =>
                    setSelected((ids) =>
                      ids.includes(worker.workerId)
                        ? ids.filter((id) => id !== worker.workerId)
                        : [...ids, worker.workerId],
                    )
                  }
                />
                <div>
                  <b>{worker.profile.gpuName}</b>
                  <small>
                    {worker.displayName ?? worker.workerId} · {t(worker.status)} ·{' '}
                    {t(worker.contributionEnabled === false ? 'OFF' : 'ON')}
                  </small>
                </div>
              </label>
            ))}
            {selected
              .filter((id) => !available.some((w) => w.workerId === id))
              .map((id) => (
                <label key={id}>
                  <input
                    type="checkbox"
                    checked
                    onChange={() => setSelected((ids) => ids.filter((value) => value !== id))}
                  />
                  {id} · {t('No longer available')}
                </label>
              ))}
          </fieldset>
        </section>
      )}
      {step === 2 && (
        <section className="setup-section">
          <h2>{t('Review before saving')}</h2>
          <dl className="setup-review">
            <div>
              <dt>{t('Experiment name')}</dt>
              <dd>{name}</dd>
            </div>
            <div>
              <dt>{t('Workload')}</dt>
              <dd>{version === 3 ? t('Custom experiment · Recipe v3') : version === 2 ? 'text_math_v2' : task}</dd>
            </div>
            <div>
              <dt>{t('Generations')}</dt>
              <dd>
                {generations} × {candidates} {t('candidates')}
              </dd>
            </div>
            <div>
              <dt>{t('Workers')}</dt>
              <dd>{selected.map((id) => available.find((w) => w.workerId === id)?.displayName ?? id).join(', ')}</dd>
            </div>
            <div>
              <dt>{t('Scheduling policy')}</dt>
              <dd>{t(POLICY_LABEL[policy] ?? policy)}</dd>
            </div>
            <div>
              <dt>{t('Coordinator')}</dt>
              <dd>
                {(() => {
                  const device = cap.data?.coordinatorDevices?.find((d) => d.deviceId === coordinator);
                  return device ? (device.displayName ?? device.workerId) : t('Local coordinator');
                })()}
              </dd>
            </div>
            <div>
              <dt>{t('Model')}</dt>
              <dd>{version >= 2 ? customModel?.reference : cap.data?.modelId}</dd>
            </div>
            {version === 3 &&
              v3ReviewRows(v3, {
                dataset: dataList.data?.find((d) => d.datasetId === datasetId)?.name ?? datasetId,
                batchSize,
                batchSeed,
                sigma,
                sigmaSchedule: schedule,
                sigmaMinimum: minimum,
                alpha,
                maxNewTokens: maxTokens,
              }).map(([label, value]) => (
                <div key={label}>
                  <dt>{t(label)}</dt>
                  <dd>{t(value)}</dd>
                </div>
              ))}
            {version === 3 && (
              <div>
                <dt>{t('Audit rate (%)')}</dt>
                <dd>{auditPercent}</dd>
              </div>
            )}
            {version === 3 && (
              <div>
                <dt>{t('Generation hard cap (seconds)')}</dt>
                <dd>{hardCap.trim() || t('Automatic')}</dd>
              </div>
            )}
            {version === 3 && (
              <div>
                <dt>{t('Stall time (seconds)')}</dt>
                <dd>{stall.trim() || '300'}</dd>
              </div>
            )}
          </dl>
          <details className="advanced-panel">
            <summary>{t('Backup policy')}</summary>
            <div className="setup-grid">
              <label className="fg">
                {t('Backup every K generations')}
                <input
                  className="inp"
                  type="number"
                  required
                  min={1}
                  max={1000}
                  value={interval}
                  onChange={(e) => setInterval(Number(e.target.value))}
                />
              </label>
              <label className="fg">
                {t('Keep N recovery points')}
                <input
                  className="inp"
                  type="number"
                  required
                  min={1}
                  max={1000}
                  value={retain}
                  onChange={(e) => setRetain(Number(e.target.value))}
                />
              </label>
            </div>
          </details>
          <p className="note">{t('Saving creates a draft. Submit it from the experiment page when ready.')}</p>
        </section>
      )}
      {error && (
        <p className="note err" role="alert">
          {error}
        </p>
      )}
      <footer className="setup-footer">
        <button
          type="button"
          className="btn"
          disabled={step === 0 || pending}
          onClick={() => {
            setError('');
            setStep(step - 1);
          }}
        >
          {t('Back')}
        </button>
        <button className="btn pri" disabled={pending || !cap.data}>
          {t(step === 2 ? 'Save draft' : 'Continue')}
        </button>
      </footer>
    </form>
  );
}
