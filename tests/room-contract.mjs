// Run from the repository root with a trusted sibling checkout of adaptive-control-room.
import {strict as assert} from 'node:assert';
import {mkdtemp, readFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {EventStore} from '../../adaptive-control-room/src/store.js';
import {projectEvent} from '../../adaptive-control-room/src/events.js';

const dir = await mkdtemp(join(tmpdir(), 'devstation-room-'));
try {
  const store = new EventStore(join(dir, 'events.jsonl'));
  for (const [event_type, status, worker] of [
    ['orchestration_started', 'RUNNING', false],
    ['work_unit_status_changed', 'COMPLETED', true],
    ['orchestration_completed', 'COMPLETED', false]
  ]) {
    await store.append(projectEvent({
      event_type, status, event_id: event_type, orchestration_id: 'orch',
      ...(worker ? {work_unit_id: 'unit', execution_id: 'task'} : {})
    }));
  }
  const expected = JSON.parse(await readFile('src/integrations/room.json', 'utf8'));
  for (const [key, rows] of [
    ['operational_sessions', store.operationalSessions()],
    ['session_executions', store.operationalSessionExecutions()]
  ]) {
    assert.equal(rows.length, 1);
    for (const [field, value] of Object.entries(expected[key][0])) assert.equal(rows[0][field], value);
  }
  console.log('OK · Control Room EventStore and projectEvent match Rust fixture');
} finally {
  await rm(dir, {recursive:true, force:true});
}
