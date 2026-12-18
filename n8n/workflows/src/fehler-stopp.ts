import { workflow, node, trigger, newCredential, expr, sticky } from '@n8n/workflow-sdk';

const BASE = { __rl: true, mode: 'id', value: 'appLXW1HK6fe213yO', cachedResultName: 'StepSales' };
const T_CONFIG = { __rl: true, mode: 'id', value: 'tblF7wK3OESuyDoFJ', cachedResultName: 'Config' };
const AT = { airtableTokenApi: newCredential('StepSales Airtable') };

const onError = trigger({
  type: 'n8n-nodes-base.errorTrigger',
  version: 1,
  config: { name: 'On workflow error' },
  output: [{ json: { execution: { id: '123', url: 'https://n8n.activi.io/execution/123', error: { message: 'Airtable 503' }, lastNodeExecuted: 'Find eligible leads' }, workflow: { id: 'abc', name: 'StepSales – Dispatcher' } } }]
});

const loadConfig = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Load config',
    executeOnce: true,
    // #520 (M9): kurzer Airtable-Ausfall darf den Stopp nicht verhindern
    retryOnFail: true,
    maxTries: 3,
    waitBetweenTries: 3000,
    onError: 'continueRegularOutput',
    alwaysOutputData: true,
    notes: 'Drei Versuche. Scheitert das Lesen trotzdem, läuft der Workflow weiter: „Build stop“ meldet den Fall und bricht dann mit Fehler ab.',
    parameters: { resource: 'record', operation: 'search', authentication: 'airtableTokenApi', base: BASE, table: T_CONFIG, returnAll: true, options: { fields: ['Schlüssel', 'Wert', 'Beschreibung'] } },
    credentials: AT
  },
  output: [{ json: { id: 'recaVJAccCixYgmwv', 'Schlüssel': 'dial_enabled', 'Wert': 'true', Beschreibung: 'Kill-Switch' } }]
});

const buildStop = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Build stop',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const flat = (j) => Object.assign({ id: j.id }, j.fields || j);
const ev = $('On workflow error').first().json;
const rows = $('Load config').all().map((i) => flat(i.json)).filter((r) => r.id);
const by = {};
rows.forEach((r) => { if (r['Schlüssel']) by[r['Schlüssel']] = r; });
const sw = by.dial_enabled;
// #520 (M9): Ohne Config kein Stopp und keine Mail-Adresse. Fehler werfen, damit die Ausführung in n8n rot
// ist. Der Dispatcher liest dieselbe Config im Gate; solange Airtable nicht antwortet, wählt er nicht.
if (!sw) throw new Error('Config dial_enabled nicht lesbar – Wählen konnte nicht automatisch gestoppt werden, sofort in Airtable prüfen');
const when = DateTime.now().setZone('Europe/Berlin').toFormat('dd.MM.yyyy HH:mm');
const wf = (ev.workflow && ev.workflow.name) || 'unbekannt';
const nodeName = (ev.execution && ev.execution.lastNodeExecuted) || '-';
const msg = String((ev.execution && ev.execution.error && ev.execution.error.message) || 'unbekannter Fehler').slice(0, 300);
const url = (ev.execution && ev.execution.url) || '';
const note = 'Kill-Switch (true/false). AUTO-STOP ' + when + ': ' + wf + ' / ' + nodeName + ': ' + msg;
const mailTo = String((by.alarm_email && by.alarm_email['Wert']) || (by.absender_adresse && by.absender_adresse['Wert']) || '').trim();
return [{ json: {
  id: sw.id,
  'Wert': 'false',
  'Beschreibung': note,
  _was: String(sw['Wert'] || ''),
  _mail_to: mailTo,
  _subject: 'StepSales: Wählen gestoppt (' + wf + ')',
  _body: 'Das automatische Wählen wurde gestoppt.\\n\\nWorkflow: ' + wf + '\\nNode: ' + nodeName + '\\nFehler: ' + msg + '\\nAusführung: ' + url + '\\n\\nNach Prüfung in Airtable Config.dial_enabled wieder auf true setzen (Runbook kill-switch.md).',
} }];`
    }
  },
  output: [{ json: { id: 'recaVJAccCixYgmwv', Wert: 'false', Beschreibung: 'AUTO-STOP', _was: 'true', _mail_to: 'owner@example.com', _subject: 'StepSales: Wählen gestoppt', _body: 'Text' } }]
});

const stopDialing = node({
  type: 'n8n-nodes-base.airtable',
  version: 2.2,
  config: {
    name: 'Turn off dialing',
    retryOnFail: true,
    maxTries: 3,
    waitBetweenTries: 3000,
    // #520 (M9): Auch wenn das Schreiben scheitert, geht die Mail raus (mit Warnung, siehe „Build alert“)
    onError: 'continueRegularOutput',
    parameters: {
      resource: 'record', operation: 'update', authentication: 'airtableTokenApi', base: BASE, table: T_CONFIG,
      columns: { mappingMode: 'autoMapInputData', value: {}, matchingColumns: ['id'], schema: [{ id: 'id', displayName: 'id', required: false, defaultMatch: true, display: true, type: 'string', readOnly: true, removed: false }] },
      options: { typecast: true, ignoreFields: '_was,_mail_to,_subject,_body' }
    },
    credentials: AT
  },
  output: [{ json: { id: 'recaVJAccCixYgmwv' } }]
});

const buildAlert = node({
  type: 'n8n-nodes-base.code',
  version: 2,
  config: {
    name: 'Build alert',
    notes: 'Mail-Text je nach Ergebnis von „Turn off dialing“: gestoppt oder NICHT gestoppt (#520).',
    parameters: {
      mode: 'runOnceForAllItems',
      jsCode: `const stop = $('Build stop').first().json;
const res = $('Turn off dialing').all().map((i) => i.json)[0] || {};
const fields = res.fields || res;
// Gestoppt nur, wenn Airtable den Datensatz mit Wert false zurückgibt; ein Fehler-Item hat kein id/Wert.
const stopped = !res.error && res.id === stop.id && String(fields['Wert']) === 'false';
const subject = stopped ? stop._subject : 'StepSales: WÄHLEN NICHT GESTOPPT – sofort handeln (' + stop._subject.replace(/^StepSales: /, '') + ')';
const head = stopped ? '' : 'ACHTUNG: Config.dial_enabled konnte nicht auf false gesetzt werden. Bitte sofort in Airtable oder in Voice Control ausschalten.\\n\\n';
const body = stopped ? stop._body : head + stop._body.replace('Das automatische Wählen wurde gestoppt.', 'Das automatische Wählen sollte gestoppt werden.');
return [{ json: { stopped, mail_to: stop._mail_to, subject, body } }];`
    }
  },
  output: [{ json: { stopped: true, mail_to: 'owner@example.com', subject: 'StepSales: Wählen gestoppt', body: 'Text' } }]
});

const alertOwner = node({
  type: 'n8n-nodes-base.gmail',
  version: 2.2,
  config: {
    name: 'Alert owner',
    onError: 'continueRegularOutput',
    parameters: {
      resource: 'message', operation: 'send', authentication: 'oAuth2',
      sendTo: expr("{{ $('Build alert').first().json.mail_to }}"),
      subject: expr("{{ $('Build alert').first().json.subject }}"),
      emailType: 'text',
      message: expr("{{ $('Build alert').first().json.body }}"),
      options: { appendAttribution: false }
    },
    credentials: { gmailOAuth2: newCredential('StepSales Gmail') }
  },
  output: [{ json: { id: '18c0000000000000' } }]
});

const note = sticky('## Fehler-Stopp (fail-closed)\nError-Workflow für Dispatcher, Ergebnisabgleich und Agent-Tools.\nJeder Fehler setzt Config.dial_enabled = false und schreibt Ursache + Zeit in Config.Beschreibung.\nLesen und Schreiben je drei Versuche; die Alarm-Mail geht auch raus, wenn das Schreiben scheitert, dann mit „WÄHLEN NICHT GESTOPPT“ (#520).\nAlarm-Mail an Config.alarm_email (sonst absender_adresse).\nWieder einschalten nur manuell nach Prüfung: docs/runbooks/kill-switch.md', [onError, loadConfig, buildStop], { color: 3 });

export default workflow('stepsales-fehler-stopp', 'StepSales – Fehler-Stopp')
  .add(onError)
  .to(loadConfig)
  .to(buildStop)
  .to(stopDialing)
  .to(buildAlert)
  .to(alertOwner)
  .add(note);
