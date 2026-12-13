import { test } from 'node:test';
import assert from 'node:assert/strict';
import { coordinatorInstallCommand, linuxInstallCommand } from '../src/lib/linuxInstall.ts';

test('a same-origin installer fetches its bundle from this lab, not the address baked into the script', () => {
  assert.equal(
    linuxInstallCommand('/downloads/install-worker.sh', 'https://lab.example.org'),
    "curl -fsSL 'https://lab.example.org/downloads/install-worker.sh' | " +
      "HETEROES_DOWNLOADS='https://lab.example.org/downloads' bash",
  );
});

test('a private-transfer installer keeps the private address for both downloads', () => {
  assert.equal(
    linuxInstallCommand('http://100.64.0.1:8002/downloads/install-worker.sh', 'https://lab.example.org'),
    "curl -fsSL 'http://100.64.0.1:8002/downloads/install-worker.sh' | " +
      "HETEROES_DOWNLOADS='http://100.64.0.1:8002/downloads' bash",
  );
});

test('an address that could break out of the shell command is never shown', () => {
  for (const url of [
    "/downloads/install-worker.sh'; rm -rf ~; '",
    'javascript:alert(1)',
    'file:///etc/install-worker.sh',
    'ftp://lab.example.org/downloads/install-worker.sh',
    'https://lab.example.org/downloads/install worker.sh',
    '',
  ]) {
    assert.equal(linuxInstallCommand(url, 'https://lab.example.org'), null, url);
  }
});

test('the Lab Server installer gets the same command, and a Worker script is not taken for it', () => {
  assert.equal(
    linuxInstallCommand('/downloads/install-lab.sh', 'https://lab.example.org', 'install-lab.sh'),
    "curl -fsSL 'https://lab.example.org/downloads/install-lab.sh' | " +
      "HETEROES_DOWNLOADS='https://lab.example.org/downloads' bash",
  );
  assert.equal(linuxInstallCommand('/downloads/install-worker.sh', 'https://lab.example.org', 'install-lab.sh'), null);
});

test('the coordinator command adds its address, and only a plain IPv4 address', () => {
  assert.equal(
    coordinatorInstallCommand('/downloads/install-worker.sh', 'https://lab.example.org', ' 172.17.0.2 '),
    "curl -fsSL 'https://lab.example.org/downloads/install-worker.sh' | " +
      "HETEROES_DOWNLOADS='https://lab.example.org/downloads' HETEROES_COORDINATOR_HOST=172.17.0.2 bash",
  );
  for (const host of ['', '256.1.1.1', '1.2.3', '1.2.3.4; rm -rf ~', 'gpu.example.org']) {
    assert.equal(
      coordinatorInstallCommand('/downloads/install-worker.sh', 'https://lab.example.org', host),
      null,
      host,
    );
  }
});
