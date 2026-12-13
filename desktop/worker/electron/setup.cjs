const fs = require('node:fs');
const fsp = fs.promises;
const path = require('node:path');
const crypto = require('node:crypto');
const { execFileSync } = require('node:child_process');
const { verifiedDownload, digest } = require('@heteroes/desktop-shared/download.cjs');
const { run, extract } = require('@heteroes/desktop-shared/runtime.cjs');
const { agentEnv } = require('./agent-env.cjs');
const { leavesReserve } = require('@heteroes/desktop-shared/disk.cjs');
const DATA_FOLDER_NAME = 'HeteroES-Worker-data';
class Setup {
  constructor(root, resources, onProgress = () => {}) {
    this.root = root;
    this.resources = resources;
    this.onProgress = onProgress;
    this.progress = { stage: 'NOT_INSTALLED' };
    this.running = false;
    const storageFile = path.join(root, 'storage.json');
    this.storage = fs.existsSync(storageFile) ? JSON.parse(fs.readFileSync(storageFile, 'utf8')) : {};
    if (
      Object.keys(this.storage).some(
        (key) => !['downloads', 'models', 'artifacts', 'runtimes', 'volumeUUID'].includes(key),
      )
    )
      throw Error('INVALID_STORAGE_DIRECTORY');
    if (
      this.storage.volumeUUID !== undefined &&
      (process.platform !== 'linux' ||
        typeof this.storage.volumeUUID !== 'string' ||
        !/^[a-fA-F0-9-]+$/.test(this.storage.volumeUUID))
    )
      throw Error('INVALID_STORAGE_VOLUME');
    for (const value of [
      this.storage.downloads,
      this.storage.models,
      this.storage.artifacts,
      this.storage.runtimes,
    ].filter((value) => value !== undefined)) {
      if (
        typeof value !== 'string' ||
        !path.isAbsolute(value) ||
        value === '/mnt/sekai' ||
        value.startsWith('/mnt/sekai/')
      )
        throw Error('INVALID_STORAGE_DIRECTORY');
    }
  }
  checkStorage() {
    if (!this.storage.volumeUUID) return;
    try {
      const expected = fs.realpathSync('/dev/disk/by-uuid/' + this.storage.volumeUUID);
      for (const directory of [this.storage.downloads, this.storage.models, this.storage.artifacts].filter(Boolean)) {
        let ancestor = directory;
        while (!fs.existsSync(ancestor)) ancestor = path.dirname(ancestor);
        const source = execFileSync('findmnt', ['-rn', '-T', ancestor, '-o', 'SOURCE'], {
          encoding: 'utf8',
          timeout: 5000,
        }).trim();
        if (fs.realpathSync(source) !== expected) throw Error('STORAGE_VOLUME_UNAVAILABLE');
      }
    } catch {
      throw Error('STORAGE_VOLUME_UNAVAILABLE');
    }
  }
  profile() {
    const profile = JSON.parse(fs.readFileSync(path.join(this.resources, 'profile.json'), 'utf8'));
    const platform = process.platform === 'win32' ? 'windows' : 'linux';
    if (!['win32', 'linux'].includes(process.platform)) throw Error('PLATFORM_UNSUPPORTED');
    return { ...profile, platform, selected: profile.platforms[platform] };
  }
  paths() {
    const profile = this.profile();
    const hash = crypto.createHash('sha256').update(JSON.stringify(profile)).digest('hex').slice(0, 12);
    const root = path.join(this.storage.runtimes ?? path.join(this.root, 'runtimes'), hash);
    return {
      root,
      python: path.join(root, 'python', process.platform === 'win32' ? 'python.exe' : 'bin/python3.12'),
      model: path.join(this.storage.models ?? path.join(root, 'models'), profile.modelRevision),
      downloads: this.storage.downloads ?? path.join(this.root, 'downloads'),
      source: path.join(root, 'src'),
      scripts: path.join(root, 'scripts'),
      complete: path.join(root, 'READY.json'),
    };
  }
  /** The folder holding runtime, model and downloads: the app data folder, or the one chosen on another drive. */
  dataFolder() {
    // normalized: Electron reports the default folder with a forward slash on Windows (…\Roaming\@heteroes/worker)
    return path.normalize(this.storage.runtimes ? path.dirname(this.storage.runtimes) : this.root);
  }
  /**
   * Put runtime, model, downloads and artifacts in DATA_FOLDER_NAME inside `parent` (for example D:\), before
   * anything is installed. Only that subfolder is ever written or, on uninstall, removed; `parent` is left alone.
   */
  async chooseDataFolder(parent) {
    if (this.running) throw Error('SETUP_IN_PROGRESS');
    if (
      typeof parent !== 'string' ||
      !path.isAbsolute(parent) ||
      !fs.existsSync(parent) ||
      !fs.statSync(parent).isDirectory()
    )
      throw Error('INVALID_STORAGE_DIRECTORY');
    if (this.status().installed) throw Error('RUNTIME_ALREADY_INSTALLED');
    const data = path.join(parent, DATA_FOLDER_NAME);
    await fsp.mkdir(data, { recursive: true, mode: 0o700 });
    const storage = {
      runtimes: path.join(data, 'runtimes'),
      models: path.join(data, 'models'),
      downloads: path.join(data, 'downloads'),
      artifacts: path.join(data, 'artifacts'),
    };
    await fsp.mkdir(this.root, { recursive: true, mode: 0o700 });
    const file = path.join(this.root, 'storage.json');
    await fsp.writeFile(file + '.tmp', JSON.stringify(storage, null, 2), { mode: 0o600 });
    await fsp.rename(file + '.tmp', file);
    await fsp.writeFile(path.join(this.root, 'data-folder.txt'), data, { mode: 0o600 });
    this.storage = storage;
    return { dataFolder: data };
  }
  status() {
    try {
      this.checkStorage();
      const p = this.paths();
      return {
        installed:
          fs.existsSync(p.complete) &&
          fs.existsSync(p.python) &&
          fs.existsSync(path.join(p.scripts, 'run_worker.py')) &&
          this.profile().modelFiles.every((item) => {
            const file = path.join(p.model, item.name);
            return fs.existsSync(file) && fs.statSync(file).size === item.sizeBytes;
          }),
        running: this.running,
        progress: this.progress,
        dataFolder: this.dataFolder(),
      };
    } catch {
      return {
        installed: false,
        running: this.running,
        progress: this.progress,
        profileAvailable: false,
        dataFolder: this.dataFolder(),
      };
    }
  }
  async install() {
    if (this.running) throw Error('SETUP_IN_PROGRESS');
    this.running = true;
    const update = (value) => {
      this.progress = value;
      this.onProgress(value);
    };
    try {
      this.checkStorage();
      const profile = this.profile(),
        p = this.paths();
      if (this.status().installed) return this.status();
      await fsp.mkdir(p.root, { recursive: true, mode: 0o700 });
      const runtimeBytes = [profile.selected.python, ...profile.selected.wheels].reduce(
        (sum, item) => sum + item.sizeBytes,
        0,
      );
      const modelBytes = profile.modelFiles.reduce((sum, item) => sum + item.sizeBytes, 0);
      const volumes = new Map();
      for (const [directory, required] of [
        [p.root, runtimeBytes * 2 + 512 * 1024 * 1024],
        [p.downloads, runtimeBytes],
        [p.model, modelBytes],
      ]) {
        await fsp.mkdir(directory, { recursive: true, mode: 0o700 });
        const { dev } = await fsp.stat(directory),
          space = await fsp.statfs(directory);
        const previous = volumes.get(dev) ?? { required: 0, free: Number(space.bavail) * Number(space.bsize) };
        previous.required += required;
        volumes.set(dev, previous);
      }
      if ([...volumes.values()].some((volume) => !leavesReserve(volume.free, volume.required)))
        throw Error('INSUFFICIENT_DISK_SPACE');
      const cache = p.downloads;
      update({ stage: 'PYTHON' });
      const archive = await verifiedDownload(profile.selected.python, cache, (v) => update({ stage: 'PYTHON', ...v }));
      await extract(archive, p.root);
      const runtime = path.join(this.resources, 'runtime.tar.gz');
      if ((await digest(runtime)) !== profile.runtimeSha256) throw Error('RUNTIME_CHECKSUM_MISMATCH');
      await extract(runtime, p.root);
      const wheelhouse = path.join(cache, profile.platform);
      for (const wheel of profile.selected.wheels) {
        this.checkStorage();
        await verifiedDownload(wheel, wheelhouse, (v) => update({ stage: 'DEPENDENCIES', ...v }));
      }
      update({ stage: 'INSTALLING' });
      await run(
        p.python,
        [
          '-m',
          'pip',
          'install',
          '--no-index',
          // the lock file is the complete reviewed set (Linux: vLLM without the torchaudio it declares)
          '--no-deps',
          '--find-links',
          wheelhouse,
          '--require-hashes',
          '-r',
          path.join(this.resources, profile.selected.lockFile),
        ],
        { env: { ...process.env, PYTHONNOUSERSITE: '1', PYTHONUTF8: '1' } },
      );
      for (const model of profile.modelFiles) {
        this.checkStorage();
        await verifiedDownload(model, p.model, (v) => update({ stage: 'MODEL', ...v }));
      }
      await fsp.writeFile(p.complete, JSON.stringify(readyRecord(profile, new Date())), { mode: 0o600 });
      update({ stage: 'READY' });
      return this.status();
    } catch (error) {
      update({ stage: 'ERROR', code: error.message });
      throw error;
    } finally {
      this.running = false;
    }
  }
  async selfTest() {
    if (!this.status().installed) throw Error('RUNTIME_NOT_INSTALLED');
    if (this.running) throw Error('SETUP_IN_PROGRESS');
    this.running = true;
    const p = this.paths();
    let buffer = '',
      result,
      error;
    try {
      await run(p.python, ['-m', 'heteroes.product.qualification'], {
        cwd: p.root,
        env: agentEnv(p.python, p.source),
        input: { modelPath: p.model, referencePath: path.join(this.resources, 'reference.json') },
        onLine: (chunk) => {
          buffer += chunk;
          const lines = buffer.split('\n');
          buffer = lines.pop();
          for (const line of lines) {
            try {
              const row = JSON.parse(line);
              if (row.progress) {
                this.progress = { stage: 'SELF_TEST', ...row.progress };
                this.onProgress(this.progress);
              }
              if (row.result) result = row.result;
              if (row.error) error = row.code;
            } catch {}
          }
        },
      });
      if (!result || error) throw Error(error || 'COMPATIBILITY_FAILED');
      return result;
    } catch (failure) {
      const code = error || failure.message;
      this.progress = { stage: 'ERROR', code };
      this.onProgress(this.progress);
      throw Error(code);
    } finally {
      this.running = false;
    }
  }
}
function readyRecord(profile, verifiedAt) {
  if (typeof profile.profile !== 'string' || !profile.profile) throw Error('PROFILE_INVALID');
  return { profile: profile.profile, platform: profile.platform, verifiedAt: verifiedAt.toISOString() };
}
module.exports = { Setup, run, extract, readyRecord };
